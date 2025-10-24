from flask import Flask, request, jsonify, render_template_string
from flask_cors import CORS
import os
from dotenv import load_dotenv
import logging

try:
    from trading_bot import BasicBot  
except ImportError:
    try:
        from bot import BasicBot
    except ImportError:
        print("ERROR: Could not import BasicBot. Please update the import statement in app.py")
        print("Change line 13 to match your bot file name")
        BasicBot = None

load_dotenv()

app = Flask(__name__)
CORS(app)  

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


api_key = os.getenv('BINANCE_TESTNET_API_KEY') or os.getenv('BINANCE_API_KEY')
api_secret = os.getenv('BINANCE_TESTNET_API_SECRET') or os.getenv('BINANCE_API_SECRET')

if not api_key or not api_secret:
    logger.error("API credentials not found in environment variables!")
    print("\n" + "="*60)
    print("ERROR: Missing API Credentials!")
    print("="*60)
    print("Looked for: BINANCE_TESTNET_API_KEY or BINANCE_API_KEY")
    print("            BINANCE_TESTNET_API_SECRET or BINANCE_API_SECRET")
    print("\nCurrent .env variables found:")
    print(f"  BINANCE_TESTNET_API_KEY: {'✓ Found' if os.getenv('BINANCE_TESTNET_API_KEY') else '✗ Not found'}")
    print(f"  BINANCE_TESTNET_API_SECRET: {'✓ Found' if os.getenv('BINANCE_TESTNET_API_SECRET') else '✗ Not found'}")
    print("="*60 + "\n")
    bot = None
elif BasicBot is None:
    logger.error("BasicBot class not imported!")
    print("\n" + "="*60)
    print("ERROR: Could not import BasicBot class!")
    print("="*60)
    print("Please ensure trading_bot.py is in the same directory")
    print("="*60 + "\n")
    bot = None
else:
    try:
        print(f"\nInitializing bot with API Key: {api_key[:10]}...{api_key[-4:]}")
        bot = BasicBot(api_key, api_secret, testnet=True)
        logger.info("Trading bot initialized successfully")
        print("✓ Bot initialized successfully!\n")
    except Exception as e:
        logger.error(f"Failed to initialize bot: {str(e)}")
        print(f"\n✗ ERROR initializing bot: {str(e)}\n")
        import traceback
        traceback.print_exc()
        bot = None


def check_bot():
    """Check if bot is initialized"""
    if bot is None:
        return jsonify({'error': 'Bot not initialized. Check API credentials.'}), 500
    return None


# HTML Template for the UI
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Binance Futures Trading Bot</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        
        .container {
            max-width: 1200px;
            margin: 0 auto;
        }
        
        .header {
            background: white;
            border-radius: 15px;
            padding: 30px;
            margin-bottom: 20px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        }
        
        .header h1 {
            color: #667eea;
            margin-bottom: 10px;
        }
        
        .status {
            display: inline-block;
            padding: 8px 16px;
            border-radius: 20px;
            font-size: 14px;
            font-weight: 600;
            margin-top: 10px;
        }
        
        .status.connected {
            background: #10b981;
            color: white;
        }
        
        .status.disconnected {
            background: #ef4444;
            color: white;
        }
        
        .grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            margin-bottom: 20px;
        }
        
        .card {
            background: white;
            border-radius: 15px;
            padding: 25px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        }
        
        .card h2 {
            color: #333;
            margin-bottom: 20px;
            font-size: 20px;
        }
        
        .form-group {
            margin-bottom: 15px;
        }
        
        label {
            display: block;
            margin-bottom: 5px;
            color: #666;
            font-weight: 600;
            font-size: 14px;
        }
        
        input, select {
            width: 100%;
            padding: 12px;
            border: 2px solid #e5e7eb;
            border-radius: 8px;
            font-size: 14px;
            transition: border-color 0.3s;
        }
        
        input:focus, select:focus {
            outline: none;
            border-color: #667eea;
        }
        
        button {
            width: 100%;
            padding: 12px;
            background: #667eea;
            color: white;
            border: none;
            border-radius: 8px;
            font-size: 16px;
            font-weight: 600;
            cursor: pointer;
            transition: background 0.3s;
        }
        
        button:hover {
            background: #5568d3;
        }
        
        button:disabled {
            background: #9ca3af;
            cursor: not-allowed;
        }
        
        button.danger {
            background: #ef4444;
        }
        
        button.danger:hover {
            background: #dc2626;
        }
        
        button.success {
            background: #10b981;
        }
        
        button.success:hover {
            background: #059669;
        }
        
        .result {
            margin-top: 20px;
            padding: 15px;
            border-radius: 8px;
            background: #f3f4f6;
            display: none;
        }
        
        .result.show {
            display: block;
        }
        
        .result pre {
            white-space: pre-wrap;
            word-wrap: break-word;
            color: #333;
            font-size: 13px;
        }
        
        .loading {
            display: inline-block;
            width: 16px;
            height: 16px;
            border: 3px solid rgba(255,255,255,0.3);
            border-radius: 50%;
            border-top-color: white;
            animation: spin 0.8s linear infinite;
        }
        
        @keyframes spin {
            to { transform: rotate(360deg); }
        }
        
        .balance-info {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 15px;
            margin-top: 15px;
        }
        
        .balance-item {
            background: #f9fafb;
            padding: 15px;
            border-radius: 8px;
            text-align: center;
        }
        
        .balance-label {
            font-size: 12px;
            color: #666;
            margin-bottom: 5px;
        }
        
        .balance-value {
            font-size: 20px;
            font-weight: 700;
            color: #667eea;
        }
        
        .orders-table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 15px;
        }
        
        .orders-table th,
        .orders-table td {
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #e5e7eb;
        }
        
        .orders-table th {
            background: #f9fafb;
            font-weight: 600;
            color: #666;
            font-size: 13px;
        }
        
        .orders-table td {
            font-size: 14px;
        }
        
        .badge {
            display: inline-block;
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 12px;
            font-weight: 600;
        }
        
        .badge.buy {
            background: #d1fae5;
            color: #065f46;
        }
        
        .badge.sell {
            background: #fee2e2;
            color: #991b1b;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🚀 Binance Futures Trading Bot</h1>
            <p>Testnet Environment - Safe Testing Mode</p>
            <span class="status {{ 'connected' if bot_status else 'disconnected' }}" id="botStatus">
                {{ 'Connected' if bot_status else 'Disconnected' }}
            </span>
        </div>
        
        <div class="grid">
            <!-- Account Balance -->
            <div class="card">
                <h2>💰 Account Balance</h2>
                <button onclick="fetchBalance()" id="balanceBtn">Get Balance</button>
                <div id="balanceResult" class="result"></div>
            </div>
            
            <!-- Current Price -->
            <div class="card">
                <h2>📊 Current Price</h2>
                <div class="form-group">
                    <label>Symbol</label>
                    <input type="text" id="priceSymbol" placeholder="BTCUSDT" value="BTCUSDT">
                </div>
                <button onclick="fetchPrice()" id="priceBtn">Check Price</button>
                <div id="priceResult" class="result"></div>
            </div>
            
            <!-- Open Orders -->
            <div class="card">
                <h2>📋 Open Orders</h2>
                <div class="form-group">
                    <label>Symbol (Optional)</label>
                    <input type="text" id="ordersSymbol" placeholder="Leave empty for all">
                </div>
                <button onclick="fetchOpenOrders()" id="ordersBtn">Get Open Orders</button>
                <div id="ordersResult" class="result"></div>
            </div>
        </div>
        
        <div class="grid">
            <!-- Market Order -->
            <div class="card">
                <h2>⚡ Market Order</h2>
                <div class="form-group">
                    <label>Symbol</label>
                    <input type="text" id="marketSymbol" placeholder="BTCUSDT" value="BTCUSDT">
                </div>
                <div class="form-group">
                    <label>Side</label>
                    <select id="marketSide">
                        <option value="BUY">BUY</option>
                        <option value="SELL">SELL</option>
                    </select>
                </div>
                <div class="form-group">
                    <label>Quantity</label>
                    <input type="number" id="marketQuantity" placeholder="0.001" step="any">
                </div>
                <button onclick="placeMarketOrder()" id="marketBtn" class="success">Place Market Order</button>
                <div id="marketResult" class="result"></div>
            </div>
            
            <!-- Limit Order -->
            <div class="card">
                <h2>🎯 Limit Order</h2>
                <div class="form-group">
                    <label>Symbol</label>
                    <input type="text" id="limitSymbol" placeholder="BTCUSDT" value="BTCUSDT">
                </div>
                <div class="form-group">
                    <label>Side</label>
                    <select id="limitSide">
                        <option value="BUY">BUY</option>
                        <option value="SELL">SELL</option>
                    </select>
                </div>
                <div class="form-group">
                    <label>Quantity</label>
                    <input type="number" id="limitQuantity" placeholder="0.001" step="any">
                </div>
                <div class="form-group">
                    <label>Price</label>
                    <input type="number" id="limitPrice" placeholder="50000" step="any">
                </div>
                <button onclick="placeLimitOrder()" id="limitBtn" class="success">Place Limit Order</button>
                <div id="limitResult" class="result"></div>
            </div>
            
            <!-- Cancel Order -->
            <div class="card">
                <h2>❌ Cancel Order</h2>
                <div class="form-group">
                    <label>Symbol</label>
                    <input type="text" id="cancelSymbol" placeholder="BTCUSDT">
                </div>
                <div class="form-group">
                    <label>Order ID</label>
                    <input type="number" id="cancelOrderId" placeholder="12345">
                </div>
                <button onclick="cancelOrder()" id="cancelBtn" class="danger">Cancel Order</button>
                <div id="cancelResult" class="result"></div>
            </div>
        </div>
    </div>
    
    <script>
        async function apiCall(endpoint, method = 'GET', body = null) {
            const btn = event.target;
            const originalText = btn.innerHTML;
            btn.disabled = true;
            btn.innerHTML = '<span class="loading"></span> Loading...';
            
            try {
                const options = {
                    method,
                    headers: { 'Content-Type': 'application/json' }
                };
                if (body) options.body = JSON.stringify(body);
                
                const response = await fetch(endpoint, options);
                const data = await response.json();
                
                btn.disabled = false;
                btn.innerHTML = originalText;
                
                if (!response.ok) {
                    throw new Error(data.error || 'Request failed');
                }
                
                return data;
            } catch (error) {
                btn.disabled = false;
                btn.innerHTML = originalText;
                throw error;
            }
        }
        
        function showResult(elementId, data, isError = false) {
            const resultDiv = document.getElementById(elementId);
            resultDiv.classList.add('show');
            resultDiv.style.background = isError ? '#fee2e2' : '#d1fae5';
            resultDiv.innerHTML = `<pre>${JSON.stringify(data, null, 2)}</pre>`;
        }
        
        async function fetchBalance() {
            try {
                const data = await apiCall('/api/account/balance');
                const html = `
                    <div class="balance-info">
                        <div class="balance-item">
                            <div class="balance-label">Total Balance</div>
                            <div class="balance-value">$${parseFloat(data.totalWalletBalance).toFixed(2)}</div>
                        </div>
                        <div class="balance-item">
                            <div class="balance-label">Available</div>
                            <div class="balance-value">$${parseFloat(data.availableBalance).toFixed(2)}</div>
                        </div>
                        <div class="balance-item">
                            <div class="balance-label">Unrealized P&L</div>
                            <div class="balance-value" style="color: ${parseFloat(data.totalUnrealizedProfit) >= 0 ? '#10b981' : '#ef4444'}">
                                $${parseFloat(data.totalUnrealizedProfit).toFixed(2)}
                            </div>
                        </div>
                    </div>
                `;
                document.getElementById('balanceResult').innerHTML = html;
                document.getElementById('balanceResult').classList.add('show');
                document.getElementById('balanceResult').style.background = '#f9fafb';
            } catch (error) {
                showResult('balanceResult', { error: error.message }, true);
            }
        }
        
        async function fetchPrice() {
            try {
                const symbol = document.getElementById('priceSymbol').value;
                const data = await apiCall(`/api/price/${symbol}`);
                const html = `
                    <div style="text-align: center; padding: 20px;">
                        <div style="font-size: 14px; color: #666; margin-bottom: 10px;">${data.symbol}</div>
                        <div style="font-size: 32px; font-weight: 700; color: #10b981;">$${parseFloat(data.price).toFixed(2)}</div>
                    </div>
                `;
                document.getElementById('priceResult').innerHTML = html;
                document.getElementById('priceResult').classList.add('show');
                document.getElementById('priceResult').style.background = '#f9fafb';
            } catch (error) {
                showResult('priceResult', { error: error.message }, true);
            }
        }
        
        async function fetchOpenOrders() {
            try {
                const symbol = document.getElementById('ordersSymbol').value;
                const endpoint = symbol ? `/api/orders/open?symbol=${symbol}` : '/api/orders/open';
                const data = await apiCall(endpoint);
                
                if (data.orders.length === 0) {
                    document.getElementById('ordersResult').innerHTML = '<p style="text-align:center;padding:20px;color:#666;">No open orders</p>';
                } else {
                    let html = '<table class="orders-table"><thead><tr><th>Order ID</th><th>Symbol</th><th>Side</th><th>Quantity</th><th>Price</th></tr></thead><tbody>';
                    data.orders.forEach(order => {
                        html += `<tr>
                            <td>${order.orderId}</td>
                            <td>${order.symbol}</td>
                            <td><span class="badge ${order.side.toLowerCase()}">${order.side}</span></td>
                            <td>${order.origQty}</td>
                            <td>${order.price || 'MARKET'}</td>
                        </tr>`;
                    });
                    html += '</tbody></table>';
                    document.getElementById('ordersResult').innerHTML = html;
                }
                document.getElementById('ordersResult').classList.add('show');
                document.getElementById('ordersResult').style.background = '#f9fafb';
            } catch (error) {
                showResult('ordersResult', { error: error.message }, true);
            }
        }
        
        async function placeMarketOrder() {
            try {
                const data = await apiCall('/api/order/market', 'POST', {
                    symbol: document.getElementById('marketSymbol').value,
                    side: document.getElementById('marketSide').value,
                    quantity: parseFloat(document.getElementById('marketQuantity').value)
                });
                showResult('marketResult', data);
                document.getElementById('marketQuantity').value = '';
            } catch (error) {
                showResult('marketResult', { error: error.message }, true);
            }
        }
        
        async function placeLimitOrder() {
            try {
                const data = await apiCall('/api/order/limit', 'POST', {
                    symbol: document.getElementById('limitSymbol').value,
                    side: document.getElementById('limitSide').value,
                    quantity: parseFloat(document.getElementById('limitQuantity').value),
                    price: parseFloat(document.getElementById('limitPrice').value)
                });
                showResult('limitResult', data);
                document.getElementById('limitQuantity').value = '';
                document.getElementById('limitPrice').value = '';
            } catch (error) {
                showResult('limitResult', { error: error.message }, true);
            }
        }
        
        async function cancelOrder() {
            try {
                const data = await apiCall('/api/order/cancel', 'DELETE', {
                    symbol: document.getElementById('cancelSymbol').value,
                    order_id: parseInt(document.getElementById('cancelOrderId').value)
                });
                showResult('cancelResult', data);
                document.getElementById('cancelOrderId').value = '';
            } catch (error) {
                showResult('cancelResult', { error: error.message }, true);
            }
        }
    </script>
</body>
</html>
'''


@app.route('/')
def index():
    """Serve the main UI"""
    return render_template_string(HTML_TEMPLATE, bot_status=(bot is not None))


@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'bot_initialized': bot is not None
    })


@app.route('/api/account/balance', methods=['GET'])
def get_balance():
    """Get account balance"""
    error = check_bot()
    if error:
        return error
    
    try:
        balance = bot.get_account_balance()
        if balance:
            return jsonify({
                'totalWalletBalance': balance.get('totalWalletBalance', '0'),
                'availableBalance': balance.get('availableBalance', '0'),
                'totalUnrealizedProfit': balance.get('totalUnrealizedProfit', '0'),
                'positions': balance.get('positions', [])
            })
        else:
            return jsonify({'error': 'Failed to fetch balance'}), 500
    except Exception as e:
        logger.error(f"Error fetching balance: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/price/<symbol>', methods=['GET'])
def get_price(symbol):
    """Get current price for a symbol"""
    error = check_bot()
    if error:
        return error
    
    try:
        price = bot.get_current_price(symbol)
        if price:
            return jsonify({
                'symbol': symbol,
                'price': str(price)
            })
        else:
            return jsonify({'error': f'Failed to fetch price for {symbol}'}), 500
    except Exception as e:
        logger.error(f"Error fetching price: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/orders/open', methods=['GET'])
def get_open_orders():
    """Get all open orders"""
    error = check_bot()
    if error:
        return error
    
    try:
        symbol = request.args.get('symbol', None)
        orders = bot.get_open_orders(symbol)
        if orders is not None:
            return jsonify({'orders': orders})
        else:
            return jsonify({'error': 'Failed to fetch open orders'}), 500
    except Exception as e:
        logger.error(f"Error fetching open orders: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/order/market', methods=['POST'])
def place_market_order():
    """Place a market order"""
    error = check_bot()
    if error:
        return error
    
    try:
        data = request.get_json()
        symbol = data.get('symbol')
        side = data.get('side')
        quantity = float(data.get('quantity'))
        
        if not all([symbol, side, quantity]):
            return jsonify({'error': 'Missing required fields: symbol, side, quantity'}), 400
        
        order = bot.place_market_order(symbol, side, quantity)
        if order:
            return jsonify({'success': True, 'order': order})
        else:
            return jsonify({'error': 'Failed to place market order'}), 500
    except Exception as e:
        logger.error(f"Error placing market order: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/order/limit', methods=['POST'])
def place_limit_order():
    """Place a limit order"""
    error = check_bot()
    if error:
        return error
    
    try:
        data = request.get_json()
        symbol = data.get('symbol')
        side = data.get('side')
        quantity = float(data.get('quantity'))
        price = float(data.get('price'))
        time_in_force = data.get('timeInForce', 'GTC')
        
        if not all([symbol, side, quantity, price]):
            return jsonify({'error': 'Missing required fields: symbol, side, quantity, price'}), 400
        
        order = bot.place_limit_order(symbol, side, quantity, price, time_in_force)
        if order:
            return jsonify({'success': True, 'order': order})
        else:
            return jsonify({'error': 'Failed to place limit order'}), 500
    except Exception as e:
        logger.error(f"Error placing limit order: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/order/stop-limit', methods=['POST'])
def place_stop_limit_order():
    """Place a stop-limit order"""
    error = check_bot()
    if error:
        return error
    
    try:
        data = request.get_json()
        symbol = data.get('symbol')
        side = data.get('side')
        quantity = float(data.get('quantity'))
        stop_price = float(data.get('stop_price'))
        limit_price = float(data.get('limit_price'))
        time_in_force = data.get('timeInForce', 'GTC')
        
        if not all([symbol, side, quantity, stop_price, limit_price]):
            return jsonify({'error': 'Missing required fields'}), 400
        
        order = bot.place_stop_limit_order(symbol, side, quantity, stop_price, limit_price, time_in_force)
        if order:
            return jsonify({'success': True, 'order': order})
        else:
            return jsonify({'error': 'Failed to place stop-limit order'}), 500
    except Exception as e:
        logger.error(f"Error placing stop-limit order: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/order/cancel', methods=['DELETE'])
def cancel_order():
    """Cancel an order"""
    error = check_bot()
    if error:
        return error
    
    try:
        data = request.get_json()
        symbol = data.get('symbol')
        order_id = int(data.get('order_id'))
        
        if not all([symbol, order_id]):
            return jsonify({'error': 'Missing required fields: symbol, order_id'}), 400
        
        result = bot.cancel_order(symbol, order_id)
        if result:
            return jsonify({'success': True, 'result': result})
        else:
            return jsonify({'error': 'Failed to cancel order'}), 500
    except Exception as e:
        logger.error(f"Error cancelling order: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/order/status', methods=['GET'])
def get_order_status():
    """Get order status"""
    error = check_bot()
    if error:
        return error
    
    try:
        symbol = request.args.get('symbol')
        order_id = int(request.args.get('order_id'))
        
        if not all([symbol, order_id]):
            return jsonify({'error': 'Missing required parameters: symbol, order_id'}), 400
        
        order = bot.get_order_status(symbol, order_id)
        if order:
            return jsonify({'order': order})
        else:
            return jsonify({'error': 'Failed to fetch order status'}), 500
    except Exception as e:
        logger.error(f"Error fetching order status: {str(e)}")
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    print("=" * 60)
    print("BINANCE FUTURES TRADING BOT - WEB INTERFACE")
    print("=" * 60)
    print(f"Bot Status: {'Initialized' if bot else 'Not Initialized'}")
    print("\n🌐 Access the web interface at:")
    print("   http://localhost:5000")
    print("\n📡 API Endpoints available at:")
    print("   http://localhost:5000/api/...")
    print("=" * 60)
    app.run(debug=True, host='0.0.0.0', port=5000)