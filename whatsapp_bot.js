const { default: makeWASocket, DisconnectReason, useMultiFileAuthState, fetchLatestBaileysVersion } = require('@whiskeysockets/baileys');
const qrcode = require('qrcode-terminal');
const QRCode = require('qrcode');
const fs = require('fs');
const path = require('path');
const { spawn } = require('child_process');

// Bot configuration
const BOT_CONFIG = {
    sessionPath: './whatsapp_session',
    orderTimeout: 600000, // 10 minutes timeout for order completion
    maxRetries: 3,
    deliveryTime: '30-45 minutos'
};

// Order states
const ORDER_STATES = {
    IDLE: 'idle',
    AWAITING_NAME: 'awaiting_name',
    AWAITING_REGION: 'awaiting_region',
    AWAITING_PRODUCTS: 'awaiting_products',
    AWAITING_DISCOUNT: 'awaiting_discount',
    AWAITING_PAYMENT: 'awaiting_payment',
    CONFIRMING_ORDER: 'confirming_order'
};

// In-memory storage for user sessions
const userSessions = new Map();
const activeOrders = new Map();

// Database connection helper
async function queryDatabase(query, params = []) {
    return new Promise((resolve, reject) => {
        const python = spawn('python3', ['-c', `
import os
import psycopg2
import json
import sys
from datetime import datetime

# Database connection
conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
cursor = conn.cursor()

try:
    query = """${query}"""
    params = ${JSON.stringify(params)}
    
    cursor.execute(query, params)
    
    if query.strip().upper().startswith('SELECT'):
        result = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]
        rows = []
        for row in result:
            row_dict = {}
            for i, column in enumerate(columns):
                if isinstance(row[i], datetime):
                    row_dict[column] = row[i].isoformat()
                else:
                    row_dict[column] = row[i]
            rows.append(row_dict)
        print(json.dumps(rows))
    else:
        conn.commit()
        print(json.dumps({"affected_rows": cursor.rowcount}))
        
except Exception as e:
    conn.rollback()
    print(json.dumps({"error": str(e)}))
    
finally:
    cursor.close()
    conn.close()
        `]);

        let output = '';
        let error = '';

        python.stdout.on('data', (data) => {
            output += data.toString();
        });

        python.stderr.on('data', (data) => {
            error += data.toString();
        });

        python.on('close', (code) => {
            if (code !== 0) {
                reject(new Error(`Python script failed: ${error}`));
            } else {
                try {
                    const result = JSON.parse(output);
                    if (result.error) {
                        reject(new Error(result.error));
                    } else {
                        resolve(result);
                    }
                } catch (e) {
                    reject(new Error(`Failed to parse result: ${e.message}`));
                }
            }
        });
    });
}

// Bot functions
async function getProducts() {
    try {
        const products = await queryDatabase('SELECT id, name, price, is_active FROM products WHERE is_active = true ORDER BY name');
        return products;
    } catch (error) {
        console.error('Error fetching products:', error);
        return [];
    }
}

async function getDeliveryRegions() {
    try {
        const regions = await queryDatabase('SELECT id, name, fee, is_active FROM delivery_regions WHERE is_active = true ORDER BY name');
        return regions;
    } catch (error) {
        console.error('Error fetching delivery regions:', error);
        return [];
    }
}

async function findClientByPhone(phone) {
    try {
        const clients = await queryDatabase('SELECT id, full_name, phone, address, email FROM clients WHERE phone = %s', [phone]);
        return clients.length > 0 ? clients[0] : null;
    } catch (error) {
        console.error('Error finding client by phone:', error);
        return null;
    }
}

async function createClient(clientData) {
    try {
        const result = await queryDatabase(
            'INSERT INTO clients (full_name, phone, address, email, created_by) VALUES (%s, %s, %s, %s, 1) RETURNING id',
            [clientData.name, clientData.phone, clientData.address || 'Endereço via WhatsApp', clientData.email || null]
        );
        return result[0]?.id;
    } catch (error) {
        console.error('Error creating client:', error);
        return null;
    }
}

async function createSale(saleData) {
    try {
        const saleResult = await queryDatabase(
            `INSERT INTO sales (date, amount, description, category, payment_method, client_id, 
             delivery_region_id, delivery_fee, discount, created_by) 
             VALUES (CURRENT_DATE, %s, %s, 'Delivery', %s, %s, %s, %s, %s, 1) RETURNING id`,
            [
                saleData.amount,
                saleData.description || 'Pedido via WhatsApp',
                saleData.payment_method,
                saleData.client_id,
                saleData.delivery_region_id,
                saleData.delivery_fee,
                saleData.discount || 0
            ]
        );

        const saleId = saleResult[0]?.id;
        
        if (saleId && saleData.products) {
            for (const product of saleData.products) {
                await queryDatabase(
                    'INSERT INTO sale_items (sale_id, product_id, quantity, unit_price, total_price) VALUES (%s, %s, %s, %s, %s)',
                    [saleId, product.id, product.quantity, product.price, product.price * product.quantity]
                );
            }
        }

        return saleId;
    } catch (error) {
        console.error('Error creating sale:', error);
        return null;
    }
}

// Message formatting functions
function formatMenu(products) {
    let menu = "🍕 *CARDÁPIO PANETTERIA BASSO*\n\n";
    products.forEach((product, index) => {
        menu += `${index + 1}. *${product.name}* - R$ ${product.price.toFixed(2)}\n`;
    });
    menu += "\n📝 Para fazer seu pedido, digite o *número* ou *nome* do produto e a quantidade.\n";
    menu += "Exemplo: '1 pizza margherita' ou '2 coca-cola'";
    return menu;
}

function formatRegions(regions) {
    let regionList = "🛵 *REGIÕES DE ENTREGA*\n\n";
    regions.forEach((region, index) => {
        regionList += `${index + 1}. *${region.name}* - Taxa: R$ ${region.fee.toFixed(2)}\n`;
    });
    regionList += "\n📍 Digite o *número* ou *nome* da sua região:";
    return regionList;
}

function formatOrderSummary(order) {
    let summary = "📋 *RESUMO DO PEDIDO*\n\n";
    summary += `👤 *Cliente:* ${order.clientName}\n`;
    summary += `📍 *Região:* ${order.region.name}\n`;
    summary += `🛵 *Taxa de entrega:* R$ ${order.region.fee.toFixed(2)}\n\n`;
    
    summary += "*Produtos:*\n";
    let subtotal = 0;
    order.products.forEach(product => {
        const total = product.price * product.quantity;
        subtotal += total;
        summary += `• ${product.quantity}x ${product.name} - R$ ${total.toFixed(2)}\n`;
    });
    
    summary += `\n*Subtotal:* R$ ${subtotal.toFixed(2)}\n`;
    summary += `*Taxa de entrega:* R$ ${order.region.fee.toFixed(2)}\n`;
    
    if (order.discount > 0) {
        summary += `*Desconto:* -R$ ${order.discount.toFixed(2)}\n`;
    }
    
    const total = subtotal + order.region.fee - (order.discount || 0);
    summary += `\n*🎯 TOTAL:* R$ ${total.toFixed(2)}\n`;
    summary += `\n💳 *Pagamento:* ${order.payment_method}\n`;
    summary += `\n⏱️ *Tempo estimado:* ${BOT_CONFIG.deliveryTime}`;
    
    return summary;
}

// Order processing functions
function initializeOrder(phoneNumber) {
    const order = {
        id: Date.now().toString(),
        phoneNumber,
        state: ORDER_STATES.IDLE,
        clientName: null,
        region: null,
        products: [],
        discount: 0,
        payment_method: 'Dinheiro',
        createdAt: new Date()
    };
    
    activeOrders.set(phoneNumber, order);
    return order;
}

function updateOrderState(phoneNumber, newState, data = {}) {
    const order = activeOrders.get(phoneNumber);
    if (order) {
        order.state = newState;
        Object.assign(order, data);
        activeOrders.set(phoneNumber, order);
    }
    return order;
}

function parseProductInput(input, products) {
    const results = [];
    const lines = input.split('\n').filter(line => line.trim());
    
    for (const line of lines) {
        const match = line.match(/(\d+)[\s\-x]*(.+)/i);
        if (match) {
            const quantity = parseInt(match[1]);
            const productName = match[2].trim().toLowerCase();
            
            // Find product by name or number
            const product = products.find(p => 
                p.name.toLowerCase().includes(productName) || 
                productName.includes(p.name.toLowerCase())
            );
            
            if (product && quantity > 0) {
                results.push({
                    id: product.id,
                    name: product.name,
                    price: product.price,
                    quantity
                });
            }
        }
    }
    
    return results;
}

// Main bot logic
async function handleMessage(sock, message) {
    const phoneNumber = message.key.remoteJid;
    const messageText = message.message?.conversation || message.message?.extendedTextMessage?.text || '';
    
    if (!messageText || phoneNumber.includes('@g.us')) return; // Ignore group messages
    
    const cleanPhone = phoneNumber.replace('@s.whatsapp.net', '');
    let order = activeOrders.get(cleanPhone);
    
    // Initialize order if not exists
    if (!order) {
        order = initializeOrder(cleanPhone);
    }
    
    // Handle different states
    switch (order.state) {
        case ORDER_STATES.IDLE:
            await handleIdleState(sock, phoneNumber, messageText, order);
            break;
            
        case ORDER_STATES.AWAITING_NAME:
            await handleNameInput(sock, phoneNumber, messageText, order);
            break;
            
        case ORDER_STATES.AWAITING_REGION:
            await handleRegionInput(sock, phoneNumber, messageText, order);
            break;
            
        case ORDER_STATES.AWAITING_PRODUCTS:
            await handleProductInput(sock, phoneNumber, messageText, order);
            break;
            
        case ORDER_STATES.AWAITING_DISCOUNT:
            await handleDiscountInput(sock, phoneNumber, messageText, order);
            break;
            
        case ORDER_STATES.AWAITING_PAYMENT:
            await handlePaymentInput(sock, phoneNumber, messageText, order);
            break;
            
        case ORDER_STATES.CONFIRMING_ORDER:
            await handleOrderConfirmation(sock, phoneNumber, messageText, order);
            break;
    }
}

async function handleIdleState(sock, phoneNumber, messageText, order) {
    const lowerText = messageText.toLowerCase();
    
    if (lowerText.includes('oi') || lowerText.includes('olá') || lowerText.includes('pedido') || lowerText.includes('cardápio')) {
        const products = await getProducts();
        const welcomeMessage = `🍕 *Olá! Bem-vindo à Panetteria Basso!*\n\n${formatMenu(products)}\n\n👤 Para começar seu pedido, digite seu *nome completo*:`;
        
        await sock.sendMessage(phoneNumber, { text: welcomeMessage });
        updateOrderState(order.phoneNumber, ORDER_STATES.AWAITING_NAME);
    } else {
        await sock.sendMessage(phoneNumber, { 
            text: "🍕 Olá! Digite *'oi'* ou *'pedido'* para começar seu pedido na Panetteria Basso!" 
        });
    }
}

async function handleNameInput(sock, phoneNumber, messageText, order) {
    const name = messageText.trim();
    
    if (name.length < 2) {
        await sock.sendMessage(phoneNumber, { 
            text: "❌ Nome muito curto. Por favor, digite seu nome completo:" 
        });
        return;
    }
    
    const regions = await getDeliveryRegions();
    const regionMessage = formatRegions(regions);
    
    await sock.sendMessage(phoneNumber, { 
        text: `✅ Obrigado, *${name}*!\n\n${regionMessage}` 
    });
    
    updateOrderState(order.phoneNumber, ORDER_STATES.AWAITING_REGION, { clientName: name });
}

async function handleRegionInput(sock, phoneNumber, messageText, order) {
    const regions = await getDeliveryRegions();
    const input = messageText.trim().toLowerCase();
    
    let selectedRegion = null;
    
    // Try to find by number
    const regionIndex = parseInt(input) - 1;
    if (regionIndex >= 0 && regionIndex < regions.length) {
        selectedRegion = regions[regionIndex];
    } else {
        // Try to find by name
        selectedRegion = regions.find(r => 
            r.name.toLowerCase().includes(input) || 
            input.includes(r.name.toLowerCase())
        );
    }
    
    if (!selectedRegion) {
        await sock.sendMessage(phoneNumber, { 
            text: "❌ Região não encontrada. Por favor, digite o número ou nome da região:" 
        });
        return;
    }
    
    const products = await getProducts();
    const productMessage = `✅ Região selecionada: *${selectedRegion.name}* (Taxa: R$ ${selectedRegion.fee.toFixed(2)})\n\n${formatMenu(products)}\n\n📝 Digite os produtos que deseja (um por linha):\nExemplo:\n2 pizza margherita\n1 coca-cola`;
    
    await sock.sendMessage(phoneNumber, { text: productMessage });
    updateOrderState(order.phoneNumber, ORDER_STATES.AWAITING_PRODUCTS, { region: selectedRegion });
}

async function handleProductInput(sock, phoneNumber, messageText, order) {
    const products = await getProducts();
    const parsedProducts = parseProductInput(messageText, products);
    
    if (parsedProducts.length === 0) {
        await sock.sendMessage(phoneNumber, { 
            text: "❌ Nenhum produto válido encontrado. Por favor, digite no formato:\n'2 pizza margherita'\n'1 coca-cola'" 
        });
        return;
    }
    
    // Add products to order
    order.products = [...order.products, ...parsedProducts];
    
    let confirmMessage = "✅ Produtos adicionados:\n";
    parsedProducts.forEach(product => {
        confirmMessage += `• ${product.quantity}x ${product.name} - R$ ${(product.price * product.quantity).toFixed(2)}\n`;
    });
    
    confirmMessage += "\n📝 Deseja adicionar mais produtos? Digite 'sim' para continuar ou 'não' para finalizar.";
    
    await sock.sendMessage(phoneNumber, { text: confirmMessage });
    
    // Wait for confirmation to continue or finish
    setTimeout(async () => {
        const continueMessage = "💰 Tem algum desconto? Digite o valor em R$ ou '0' para continuar:";
        await sock.sendMessage(phoneNumber, { text: continueMessage });
        updateOrderState(order.phoneNumber, ORDER_STATES.AWAITING_DISCOUNT);
    }, 2000);
}

async function handleDiscountInput(sock, phoneNumber, messageText, order) {
    const input = messageText.trim().toLowerCase();
    
    if (input === 'sim' || input === 'mais') {
        const products = await getProducts();
        const productMessage = `${formatMenu(products)}\n\n📝 Digite os produtos adicionais:`;
        await sock.sendMessage(phoneNumber, { text: productMessage });
        updateOrderState(order.phoneNumber, ORDER_STATES.AWAITING_PRODUCTS);
        return;
    }
    
    const discount = parseFloat(input.replace('r$', '').replace(',', '.')) || 0;
    
    const paymentMessage = "💳 *Forma de pagamento:*\n\n1. 💵 Dinheiro\n2. 💳 Cartão de Crédito\n3. 💳 Cartão de Débito\n4. 📱 PIX\n\nDigite o número ou nome da forma de pagamento:";
    
    await sock.sendMessage(phoneNumber, { text: paymentMessage });
    updateOrderState(order.phoneNumber, ORDER_STATES.AWAITING_PAYMENT, { discount });
}

async function handlePaymentInput(sock, phoneNumber, messageText, order) {
    const input = messageText.trim().toLowerCase();
    let paymentMethod = 'Dinheiro';
    
    const paymentMethods = {
        '1': 'Dinheiro',
        '2': 'Cartão de Crédito',
        '3': 'Cartão de Débito',
        '4': 'PIX',
        'dinheiro': 'Dinheiro',
        'cartao': 'Cartão de Crédito',
        'credito': 'Cartão de Crédito',
        'debito': 'Cartão de Débito',
        'pix': 'PIX'
    };
    
    paymentMethod = paymentMethods[input] || 'Dinheiro';
    
    const summary = formatOrderSummary({ ...order, payment_method: paymentMethod });
    const confirmMessage = `${summary}\n\n✅ Confirmar pedido? Digite 'sim' para confirmar ou 'não' para cancelar.`;
    
    await sock.sendMessage(phoneNumber, { text: confirmMessage });
    updateOrderState(order.phoneNumber, ORDER_STATES.CONFIRMING_ORDER, { payment_method: paymentMethod });
}

async function handleOrderConfirmation(sock, phoneNumber, messageText, order) {
    const input = messageText.trim().toLowerCase();
    
    if (input === 'sim' || input === 'confirmar' || input === 'ok') {
        try {
            // Find or create client
            let client = await findClientByPhone(order.phoneNumber);
            if (!client) {
                const clientId = await createClient({
                    name: order.clientName,
                    phone: order.phoneNumber,
                    address: `Região: ${order.region.name}`
                });
                client = { id: clientId };
            }
            
            // Calculate totals
            const subtotal = order.products.reduce((sum, p) => sum + (p.price * p.quantity), 0);
            const total = subtotal + order.region.fee - (order.discount || 0);
            
            // Create sale
            const saleId = await createSale({
                amount: total,
                description: `Pedido WhatsApp - ${order.clientName}`,
                payment_method: order.payment_method,
                client_id: client.id,
                delivery_region_id: order.region.id,
                delivery_fee: order.region.fee,
                discount: order.discount || 0,
                products: order.products
            });
            
            if (saleId) {
                const successMessage = `🎉 *PEDIDO CONFIRMADO!*\n\n📋 *Número do pedido:* #${saleId}\n⏱️ *Tempo estimado:* ${BOT_CONFIG.deliveryTime}\n\n🍕 Obrigado pela preferência!\nEm breve seu pedido estará a caminho!`;
                
                await sock.sendMessage(phoneNumber, { text: successMessage });
                
                // Clear order
                activeOrders.delete(order.phoneNumber);
                
                console.log(`✅ Order #${saleId} created successfully for ${order.clientName}`);
            } else {
                throw new Error('Failed to create sale');
            }
            
        } catch (error) {
            console.error('Error creating order:', error);
            await sock.sendMessage(phoneNumber, { 
                text: "❌ Erro ao processar pedido. Por favor, tente novamente ou entre em contato conosco." 
            });
        }
    } else {
        await sock.sendMessage(phoneNumber, { 
            text: "❌ Pedido cancelado. Digite 'oi' para fazer um novo pedido." 
        });
        activeOrders.delete(order.phoneNumber);
    }
}

// WhatsApp connection setup
async function startBot() {
    const { state, saveCreds } = await useMultiFileAuthState(BOT_CONFIG.sessionPath);
    const { version } = await fetchLatestBaileysVersion();
    
    const sock = makeWASocket({
        auth: state,
        version,
        printQRInTerminal: true,
        browser: ['Panetteria Basso Bot', 'Desktop', '1.0.0']
    });
    
    sock.ev.on('connection.update', (update) => {
        const { connection, lastDisconnect, qr } = update;
        
        if (qr) {
            console.log('🔍 QR Code generated. Please scan with WhatsApp.');
            
            // Generate QR code for terminal display
            qrcode.generate(qr, { small: true }, (qrstring) => {
                console.log('QR Code for WhatsApp connection:');
                console.log(qrstring);
                console.log('Scan this QR code with your WhatsApp mobile app.');
            });
            
            // Generate QR code as data URL for web interface
            QRCode.toDataURL(qr, { 
                width: 300,
                margin: 2,
                color: {
                    dark: '#000000',
                    light: '#FFFFFF'
                }
            }, (err, url) => {
                if (err) {
                    console.error('Error generating QR code image:', err);
                } else {
                    try {
                        // Save QR code data URL to file for web interface
                        fs.writeFileSync('qr_code_image.txt', url);
                        console.log('QR Code image saved for web interface');
                    } catch (error) {
                        console.error('Error saving QR code image:', error);
                    }
                }
            });
            
            // Also save raw QR code data to a file for web interface
            try {
                fs.writeFileSync('qr_code.txt', qr);
                console.log('QR Code data saved to qr_code.txt');
            } catch (error) {
                console.error('Error saving QR code data:', error);
            }
        }
        
        if (connection === 'close') {
            const shouldReconnect = (lastDisconnect?.error)?.output?.statusCode !== DisconnectReason.loggedOut;
            console.log('Connection closed due to ', lastDisconnect?.error, ', reconnecting ', shouldReconnect);
            
            if (shouldReconnect) {
                setTimeout(startBot, 5000);
            }
        } else if (connection === 'open') {
            console.log('🟢 WhatsApp Bot connected successfully!');
            console.log('🤖 Bot is ready to receive orders...');
        }
    });
    
    sock.ev.on('creds.update', saveCreds);
    
    sock.ev.on('messages.upsert', async (m) => {
        const message = m.messages[0];
        if (!message.message || message.key.fromMe) return;
        
        try {
            await handleMessage(sock, message);
        } catch (error) {
            console.error('Error handling message:', error);
        }
    });
    
    // Cleanup old orders every hour
    setInterval(() => {
        const now = new Date();
        for (const [phone, order] of activeOrders.entries()) {
            if (now - order.createdAt > BOT_CONFIG.orderTimeout) {
                activeOrders.delete(phone);
                console.log(`🗑️ Cleaned up expired order for ${phone}`);
            }
        }
    }, 3600000); // 1 hour
    
    return sock;
}

// Start the bot
console.log('🚀 Starting WhatsApp Bot for Panetteria Basso...');
startBot().catch(console.error);