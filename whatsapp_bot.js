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
    WELCOME: 'welcome',
    AWAITING_NAME: 'awaiting_name',
    AWAITING_REGION: 'awaiting_region',
    MENU_CONFIRMATION: 'menu_confirmation',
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

// Generate detailed order receipt
function generateOrderReceipt(order, saleId, total) {
    const currentTime = new Date().toLocaleString('pt-BR', {
        timeZone: 'America/Sao_Paulo',
        day: '2-digit',
        month: '2-digit',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });

    let receipt = `🎉 *PEDIDO CONFIRMADO!*

📋 *Número do Pedido:* #${saleId}
📅 *Data/Hora:* ${currentTime}
👤 *Cliente:* ${order.clientName}
📍 *Entrega:* ${order.region.name}

*━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━*

📦 *PRODUTOS:*`;

    let subtotal = 0;
    order.products.forEach(product => {
        const productTotal = product.price * product.quantity;
        subtotal += productTotal;
        receipt += `\n• ${product.quantity}x ${product.name} - R$ ${productTotal.toFixed(2)}`;
    });

    receipt += `\n\n*━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━*

📊 *RESUMO FINANCEIRO:*
• Subtotal: R$ ${subtotal.toFixed(2)}
• Taxa de entrega: R$ ${order.region.fee.toFixed(2)}`;

    if (order.discount && order.discount > 0) {
        receipt += `\n• Desconto: -R$ ${order.discount.toFixed(2)}`;
    }

    receipt += `\n• *TOTAL: R$ ${total.toFixed(2)}*

💳 *Pagamento:* ${order.payment_method}
⏱️ *Tempo estimado:* ${BOT_CONFIG.deliveryTime}

*━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━*

🍕 *Obrigado pela preferência!*
Em breve seu pedido estará a caminho!

*Panetteria Basso* - Sua pizzaria de confiança! ❤️`;

    return receipt;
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
    
    // Split by both commas and new lines to handle different formats
    const items = input.split(/[,\n]/).map(item => item.trim()).filter(item => item);
    
    for (const item of items) {
        // Enhanced regex to handle various formats:
        // "Pizza Calabresa x1", "1 pizza margherita", "2x coca-cola", etc.
        const patterns = [
            /(.+?)\s*x\s*(\d+)/i,           // "Pizza Calabresa x1"
            /(\d+)\s*x\s*(.+)/i,           // "1x Pizza Calabresa"
            /(\d+)[\s\-]*(.+)/i,           // "1 pizza margherita" or "1-pizza"
            /(.+?)\s*(\d+)$/i               // "Pizza margherita 1"
        ];
        
        let quantity = 1;
        let productName = '';
        let matched = false;
        
        for (const pattern of patterns) {
            const match = item.match(pattern);
            if (match) {
                if (pattern.source.includes('(.+?)\\s*x\\s*(\\d+)')) {
                    // Format: "Product x Quantity"
                    productName = match[1].trim().toLowerCase();
                    quantity = parseInt(match[2]);
                } else if (pattern.source.includes('(\\d+)\\s*x\\s*(.+)')) {
                    // Format: "Quantity x Product"
                    quantity = parseInt(match[1]);
                    productName = match[2].trim().toLowerCase();
                } else if (pattern.source.includes('(\\d+)[\\s\\-]*(.+)')) {
                    // Format: "Quantity Product"
                    quantity = parseInt(match[1]);
                    productName = match[2].trim().toLowerCase();
                } else if (pattern.source.includes('(.+?)\\s*(\\d+)$')) {
                    // Format: "Product Quantity"
                    productName = match[1].trim().toLowerCase();
                    quantity = parseInt(match[2]);
                }
                matched = true;
                break;
            }
        }
        
        // If no quantity pattern matched, assume quantity 1 and use whole item as product name
        if (!matched) {
            productName = item.toLowerCase();
            quantity = 1;
        }
        
        if (productName && quantity > 0) {
            // Find product by name similarity (more flexible matching)
            const product = products.find(p => {
                const pNameLower = p.name.toLowerCase();
                return pNameLower.includes(productName) || 
                       productName.includes(pNameLower) ||
                       // Check for partial word matches
                       productName.split(' ').some(word => 
                           word.length > 2 && pNameLower.includes(word)
                       );
            });
            
            if (product) {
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
            
        case ORDER_STATES.WELCOME:
            await handleWelcomeState(sock, phoneNumber, messageText, order);
            break;
            
        case ORDER_STATES.AWAITING_NAME:
            await handleNameInput(sock, phoneNumber, messageText, order);
            break;
            
        case ORDER_STATES.AWAITING_REGION:
            await handleRegionInput(sock, phoneNumber, messageText, order);
            break;
            
        case ORDER_STATES.MENU_CONFIRMATION:
            await handleMenuConfirmation(sock, phoneNumber, messageText, order);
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
    const lowerText = messageText.toLowerCase().trim();
    
    // Handle cancellation at any time
    if (lowerText === 'cancelar') {
        await handleCancellation(sock, phoneNumber, order);
        return;
    }
    
    // Welcome message for first interaction
    if (lowerText.includes('oi') || lowerText.includes('olá') || lowerText.includes('hello') || lowerText.includes('bom dia') || lowerText.includes('boa tarde') || lowerText.includes('boa noite')) {
        const welcomeMessage = `Olá! 👋 Seja bem-vindo(a) à *Panetteria Basso*!

Você quer fazer um pedido? 🍕

Digite:
1️⃣ *Pedido* – para iniciar seu pedido
2️⃣ *Cardápio* – para ver o nosso cardápio completo  
3️⃣ *Ajuda* – se tiver dúvidas`;
        
        await sock.sendMessage(phoneNumber, { text: welcomeMessage });
        updateOrderState(order.phoneNumber, ORDER_STATES.WELCOME);
        return;
    }
    
    // Direct order start
    if (lowerText === 'pedido' || lowerText.includes('fazer pedido') || lowerText.includes('quero pedido')) {
        await startOrderFlow(sock, phoneNumber, order);
        return;
    }
    
    // Show menu
    if (lowerText === 'cardápio' || lowerText === 'cardapio' || lowerText.includes('menu')) {
        await sendMenuImage(sock, phoneNumber);
        return;
    }
    
    // Help
    if (lowerText === 'ajuda' || lowerText.includes('help')) {
        const helpMessage = `🤖 *Como usar o bot:*

1️⃣ Digite *"Pedido"* para fazer um pedido
2️⃣ Digite *"Cardápio"* para ver nosso menu
3️⃣ Digite *"Cancelar"* para cancelar a qualquer momento

🍕 Estamos aqui para ajudar!`;
        
        await sock.sendMessage(phoneNumber, { text: helpMessage });
        return;
    }
    
    // Default welcome for unrecognized messages
    const defaultMessage = `🍕 Olá! Bem-vindo à *Panetteria Basso*!

Digite *"oi"* para começar ou:
• *Pedido* - para fazer um pedido
• *Cardápio* - para ver o menu
• *Ajuda* - para obter ajuda`;
    
    await sock.sendMessage(phoneNumber, { text: defaultMessage });
}

// Handle welcome state responses
async function handleWelcomeState(sock, phoneNumber, messageText, order) {
    const lowerText = messageText.toLowerCase().trim();
    
    // Handle cancellation
    if (lowerText === 'cancelar') {
        await handleCancellation(sock, phoneNumber, order);
        return;
    }
    
    if (lowerText === 'pedido' || lowerText === '1') {
        await startOrderFlow(sock, phoneNumber, order);
    } else if (lowerText === 'cardápio' || lowerText === 'cardapio' || lowerText === '2') {
        await sendMenuImage(sock, phoneNumber);
    } else if (lowerText === 'ajuda' || lowerText === '3') {
        const helpMessage = `🤖 *Como usar o bot:*

1️⃣ Digite *"Pedido"* para fazer um pedido
2️⃣ Digite *"Cardápio"* para ver nosso menu
3️⃣ Digite *"Cancelar"* para cancelar a qualquer momento

🍕 Estamos aqui para ajudar!`;
        
        await sock.sendMessage(phoneNumber, { text: helpMessage });
    } else {
        // Invalid option, show menu again
        const retryMessage = `Por favor, escolha uma opção válida:

1️⃣ *Pedido* – para iniciar seu pedido
2️⃣ *Cardápio* – para ver o nosso cardápio
3️⃣ *Ajuda* – se tiver dúvidas`;
        
        await sock.sendMessage(phoneNumber, { text: retryMessage });
    }
}

// Start the order flow
async function startOrderFlow(sock, phoneNumber, order) {
    const nameMessage = `Qual é o seu nome? 🙂`;
    
    await sock.sendMessage(phoneNumber, { text: nameMessage });
    updateOrderState(order.phoneNumber, ORDER_STATES.AWAITING_NAME);
}

// Send menu image (placeholder for now - we'll add image sending capability)
async function sendMenuImage(sock, phoneNumber) {
    // For now, send text menu - we'll enhance this with image capability
    const products = await getProducts();
    const menuMessage = `🍕 *CARDÁPIO PANETTERIA BASSO*

${formatMenu(products)}

💡 *Dica:* Digite *"Pedido"* para fazer seu pedido!`;
    
    await sock.sendMessage(phoneNumber, { text: menuMessage });
}

// Handle order cancellation
async function handleCancellation(sock, phoneNumber, order) {
    const cancelMessage = `❌ Pedido cancelado.

Obrigado por entrar em contato! 
Digite *"oi"* quando quiser fazer um novo pedido. 🍕`;
    
    await sock.sendMessage(phoneNumber, { text: cancelMessage });
    
    // Reset order state
    activeOrders.delete(order.phoneNumber);
}

async function handleNameInput(sock, phoneNumber, messageText, order) {
    const input = messageText.trim();
    
    // Handle cancellation
    if (input.toLowerCase() === 'cancelar') {
        await handleCancellation(sock, phoneNumber, order);
        return;
    }
    
    if (input.length < 2) {
        await sock.sendMessage(phoneNumber, { 
            text: "❌ Nome muito curto. Por favor, digite seu nome completo:" 
        });
        return;
    }
    
    const regions = await getDeliveryRegions();
    const regionMessage = `✅ Obrigado, *${input}*!\n\nEm qual região você está? 📍\n\n${formatRegions(regions)}`;
    
    await sock.sendMessage(phoneNumber, { text: regionMessage });
    
    updateOrderState(order.phoneNumber, ORDER_STATES.AWAITING_REGION, { clientName: input });
}

async function handleRegionInput(sock, phoneNumber, messageText, order) {
    const input = messageText.trim();
    
    // Handle cancellation
    if (input.toLowerCase() === 'cancelar') {
        await handleCancellation(sock, phoneNumber, order);
        return;
    }
    
    const regions = await getDeliveryRegions();
    const lowerInput = input.toLowerCase();
    let selectedRegion = null;
    
    // Try to find by number
    const regionIndex = parseInt(input) - 1;
    if (regionIndex >= 0 && regionIndex < regions.length) {
        selectedRegion = regions[regionIndex];
    } else {
        // Try to find by name
        selectedRegion = regions.find(r => 
            r.name.toLowerCase().includes(lowerInput) || 
            lowerInput.includes(r.name.toLowerCase())
        );
    }
    
    if (!selectedRegion) {
        await sock.sendMessage(phoneNumber, { 
            text: "❌ Região não encontrada. Por favor, digite o número ou nome da região:" 
        });
        return;
    }
    
    // Ask if they want to see the menu
    const menuQuestion = `✅ Região selecionada: *${selectedRegion.name}* (Taxa: R$ ${selectedRegion.fee.toFixed(2)})

Deseja ver o cardápio novamente? 📋

Digite:
• *Sim* - para ver o cardápio
• *Não* - para continuar com o pedido`;
    
    await sock.sendMessage(phoneNumber, { text: menuQuestion });
    updateOrderState(order.phoneNumber, ORDER_STATES.MENU_CONFIRMATION, { region: selectedRegion });
}

// Handle menu confirmation step
async function handleMenuConfirmation(sock, phoneNumber, messageText, order) {
    const input = messageText.trim().toLowerCase();
    
    // Handle cancellation
    if (input === 'cancelar') {
        await handleCancellation(sock, phoneNumber, order);
        return;
    }
    
    if (input === 'sim' || input === 's') {
        // Show menu and go to product selection
        await sendMenuImage(sock, phoneNumber);
        
        const productMessage = `📝 Por favor, me diga o que deseja pedir e as quantidades. 🧾

*Exemplo:* Pizza Calabresa x1, Refrigerante x2

Digite seus produtos:`;
        
        await sock.sendMessage(phoneNumber, { text: productMessage });
        updateOrderState(order.phoneNumber, ORDER_STATES.AWAITING_PRODUCTS);
        
    } else if (input === 'não' || input === 'nao' || input === 'n') {
        // Skip menu, go directly to product selection
        const productMessage = `📝 Por favor, me diga o que deseja pedir e as quantidades. 🧾

*Exemplo:* Pizza Calabresa x1, Refrigerante x2

Digite seus produtos:`;
        
        await sock.sendMessage(phoneNumber, { text: productMessage });
        updateOrderState(order.phoneNumber, ORDER_STATES.AWAITING_PRODUCTS);
        
    } else {
        // Invalid response
        const retryMessage = `Por favor, responda com:
• *Sim* - para ver o cardápio
• *Não* - para continuar com o pedido`;
        
        await sock.sendMessage(phoneNumber, { text: retryMessage });
    }
}

async function handleProductInput(sock, phoneNumber, messageText, order) {
    const input = messageText.trim();
    
    // Handle cancellation
    if (input.toLowerCase() === 'cancelar') {
        await handleCancellation(sock, phoneNumber, order);
        return;
    }
    
    // Check if user wants to add more products or finish
    const lowerInput = input.toLowerCase();
    if (order.products && order.products.length > 0) {
        if (lowerInput === 'não' || lowerInput === 'nao' || lowerInput === 'n') {
            // Move to discount phase
            const discountMessage = `Deseja aplicar algum desconto em R$? (Se não, digite "Não") 💰`;
            await sock.sendMessage(phoneNumber, { text: discountMessage });
            updateOrderState(order.phoneNumber, ORDER_STATES.AWAITING_DISCOUNT);
            return;
        } else if (lowerInput === 'sim' || lowerInput === 's') {
            // Continue adding products
            const addMoreMessage = `📝 Digite mais produtos que deseja adicionar:

*Exemplo:* Pizza Calabresa x1, Refrigerante x2`;
            await sock.sendMessage(phoneNumber, { text: addMoreMessage });
            return;
        }
    }
    
    const products = await getProducts();
    const parsedProducts = parseProductInput(input, products);
    
    if (parsedProducts.length === 0) {
        await sock.sendMessage(phoneNumber, { 
            text: `❌ Nenhum produto válido encontrado. 

Por favor, digite no formato:
*Pizza Calabresa x1, Refrigerante x2*

ou

*1 pizza margherita*
*2 coca-cola*` 
        });
        return;
    }
    
    // Initialize products array if needed
    if (!order.products) {
        order.products = [];
    }
    
    // Add products to order
    order.products = [...order.products, ...parsedProducts];
    
    let confirmMessage = "✅ Produtos adicionados:\n";
    parsedProducts.forEach(product => {
        confirmMessage += `• ${product.quantity}x ${product.name} - R$ ${(product.price * product.quantity).toFixed(2)}\n`;
    });
    
    confirmMessage += "\n📝 Deseja adicionar mais produtos?\n• *Sim* - para adicionar mais\n• *Não* - para finalizar";
    
    await sock.sendMessage(phoneNumber, { text: confirmMessage });
}

async function handleDiscountInput(sock, phoneNumber, messageText, order) {
    const input = messageText.trim();
    
    // Handle cancellation
    if (input.toLowerCase() === 'cancelar') {
        await handleCancellation(sock, phoneNumber, order);
        return;
    }
    
    let discount = 0;
    const lowerInput = input.toLowerCase();
    
    if (lowerInput === 'não' || lowerInput === 'nao' || lowerInput === 'n' || lowerInput === '0') {
        discount = 0;
    } else {
        // Try to parse discount value
        const discountValue = parseFloat(input.replace('r$', '').replace(',', '.'));
        if (isNaN(discountValue) || discountValue < 0) {
            await sock.sendMessage(phoneNumber, { 
                text: "❌ Valor inválido. Digite o valor do desconto em R$ ou 'Não' para continuar:" 
            });
            return;
        }
        discount = discountValue;
    }
    
    const paymentMessage = `Qual será a forma de pagamento? 💰

1. 💵 *Dinheiro*
2. 💳 *Cartão de Crédito*  
3. 💳 *Cartão de Débito*
4. 📱 *PIX*

Digite o número ou nome da forma de pagamento:`;
    
    await sock.sendMessage(phoneNumber, { text: paymentMessage });
    updateOrderState(order.phoneNumber, ORDER_STATES.AWAITING_PAYMENT, { discount });
}

async function handlePaymentInput(sock, phoneNumber, messageText, order) {
    const input = messageText.trim();
    
    // Handle cancellation
    if (input.toLowerCase() === 'cancelar') {
        await handleCancellation(sock, phoneNumber, order);
        return;
    }
    
    const lowerInput = input.toLowerCase();
    let paymentMethod = 'Dinheiro';
    
    const paymentMethods = {
        '1': 'Dinheiro',
        '2': 'Cartão de Crédito',
        '3': 'Cartão de Débito',
        '4': 'PIX',
        'dinheiro': 'Dinheiro',
        'cartão': 'Cartão de Crédito',
        'cartao': 'Cartão de Crédito',
        'credito': 'Cartão de Crédito',
        'débito': 'Cartão de Débito',
        'debito': 'Cartão de Débito',
        'pix': 'PIX'
    };
    
    if (paymentMethods[lowerInput]) {
        paymentMethod = paymentMethods[lowerInput];
    } else {
        await sock.sendMessage(phoneNumber, { 
            text: "❌ Forma de pagamento não reconhecida. Por favor, escolha:\n1. Dinheiro\n2. Cartão de Crédito\n3. Cartão de Débito\n4. PIX" 
        });
        return;
    }
    
    const summary = formatOrderSummary({ ...order, payment_method: paymentMethod });
    const confirmMessage = `${summary}

Este é o seu pedido, tudo certo? ✅
Digite *Sim* para confirmar ou *Não* para cancelar.`;
    
    await sock.sendMessage(phoneNumber, { text: confirmMessage });
    updateOrderState(order.phoneNumber, ORDER_STATES.CONFIRMING_ORDER, { payment_method: paymentMethod });
}

async function handleOrderConfirmation(sock, phoneNumber, messageText, order) {
    const input = messageText.trim().toLowerCase();
    
    // Handle cancellation
    if (input === 'cancelar') {
        await handleCancellation(sock, phoneNumber, order);
        return;
    }
    
    if (input === 'não' || input === 'nao' || input === 'n') {
        await handleCancellation(sock, phoneNumber, order);
        return;
    }
    
    if (input === 'sim' || input === 's' || input === 'confirmar' || input === 'ok') {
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
                // Generate detailed receipt
                const receipt = generateOrderReceipt(order, saleId, total);
                
                await sock.sendMessage(phoneNumber, { text: receipt });
                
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