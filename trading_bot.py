import logging
import sys
import os
import time
import hmac
import hashlib
import requests
from datetime import datetime
from typing import Optional, Dict, Any
from dotenv import load_dotenv


load_dotenv()


log_filename = f'trading_bot_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_filename, encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)


if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

logger = logging.getLogger(__name__)


class BasicBot:
    """
    A simplified trading bot for Binance Futures Testnet using REST API
    Supports market and limit orders with comprehensive logging
    """
    
    def __init__(self, api_key: str, api_secret: str, testnet: bool = True):
        """
        Initialize the trading bot
        
        Args:
            api_key: Binance API key
            api_secret: Binance API secret
            testnet: Use testnet environment (default: True)
        """
        self.api_key = api_key
        self.api_secret = api_secret
        self.time_offset = 0  # Time offset to sync with server
        
        if testnet:
            self.base_url = "https://testnet.binancefuture.com"
            logger.info("Initialized bot with Binance Futures Testnet")
        else:
            self.base_url = "https://fapi.binance.com"
            logger.warning("Initialized bot with LIVE Binance - USE WITH CAUTION!")
        
        # Sync time with server
        self._sync_time()
        
       
        self.test_connection()
    
    def _generate_signature(self, query_string: str) -> str:
        """Generate HMAC SHA256 signature"""
        return hmac.new(
            self.api_secret.encode('utf-8'),
            query_string.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
    
    def _get_timestamp(self) -> int:
        """Get current timestamp in milliseconds with server time offset"""
        return int(time.time() * 1000) + self.time_offset
    
    def _sync_time(self) -> None:
        """Synchronize local time with Binance server time"""
        try:
            url = f"{self.base_url}/fapi/v1/time"
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                server_time = response.json()['serverTime']
                local_time = int(time.time() * 1000)
                self.time_offset = server_time - local_time
                logger.info(f"Time synchronized. Offset: {self.time_offset}ms")
            else:
                logger.warning("Could not sync time with server, using local time")
        except Exception as e:
            logger.warning(f"Time sync failed: {str(e)}, using local time")
    
    def _make_request(self, method: str, endpoint: str, params: Optional[Dict] = None, 
                     signed: bool = False) -> Optional[Dict]:
        """
        Make HTTP request to Binance API
        
        Args:
            method: HTTP method (GET, POST, DELETE)
            endpoint: API endpoint
            params: Request parameters
            signed: Whether request needs signature
        """
        url = f"{self.base_url}{endpoint}"
        headers = {'X-MBX-APIKEY': self.api_key}
        
        if params is None:
            params = {}
        
        # Add timestamp for signed requests
        if signed:
            params['timestamp'] = self._get_timestamp()
            query_string = '&'.join([f"{k}={v}" for k, v in params.items()])
            params['signature'] = self._generate_signature(query_string)
        
        logger.info(f"Request: {method} {url}")
        logger.debug(f"Parameters: {params}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, params=params, timeout=10)
            elif method == 'POST':
                response = requests.post(url, headers=headers, params=params, timeout=10)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers, params=params, timeout=10)
            else:
                logger.error(f"Unsupported HTTP method: {method}")
                return None
            
            
            logger.info(f"Response Status: {response.status_code}")
            logger.debug(f"Response Headers: {response.headers}")
            
            if response.status_code == 200:
                data = response.json()
                logger.debug(f"Response Data: {data}")
                return data
            else:
                error_data = response.json() if response.text else {}
                logger.error(f"API Error: {response.status_code} - {error_data}")
                return None
                
        except requests.exceptions.Timeout:
            logger.error("Request timeout")
            return None
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error: {str(e)}")
            return None
    
    def test_connection(self) -> bool:
        """Test API connection and log account info"""
        try:
            # Test server time
            time_response = self._make_request('GET', '/fapi/v1/time')
            if time_response:
                logger.info(f"Server time: {time_response.get('serverTime')}")
            
            # Get account info
            account_info = self._make_request('GET', '/fapi/v2/account', signed=True)
            if account_info:
                logger.info("Successfully connected to Binance Futures API")
                logger.info(f"Account balance: {account_info.get('totalWalletBalance', 'N/A')} USDT")
                return True
            else:
                logger.error("Failed to get account information")
                return False
                
        except Exception as e:
            logger.error(f"Connection test failed: {str(e)}")
            return False
    
    def get_exchange_info(self, symbol: Optional[str] = None) -> Optional[Dict]:
        """Get exchange information and trading rules"""
        endpoint = '/fapi/v1/exchangeInfo'
        params = {'symbol': symbol} if symbol else {}
        return self._make_request('GET', endpoint, params=params)
    
    def get_symbol_info(self, symbol: str) -> Optional[Dict]:
        """Get trading rules for a specific symbol"""
        try:
            exchange_info = self.get_exchange_info(symbol)
            if exchange_info and 'symbols' in exchange_info:
                for s in exchange_info['symbols']:
                    if s['symbol'] == symbol:
                        logger.info(f"Symbol info retrieved for {symbol}")
                        return s
            logger.error(f"Symbol {symbol} not found")
            return None
        except Exception as e:
            logger.error(f"Failed to get symbol info: {str(e)}")
            return None
    
    def validate_order_params(self, symbol: str, side: str, order_type: str, 
                            quantity: float, price: Optional[float] = None) -> bool:
        """
        Validate order parameters before placing order
        
        Args:
            symbol: Trading pair (e.g., 'BTCUSDT')
            side: 'BUY' or 'SELL'
            order_type: 'MARKET' or 'LIMIT'
            quantity: Order quantity
            price: Order price (required for LIMIT orders)
        """
        # Validate side
        if side not in ['BUY', 'SELL']:
            logger.error(f"Invalid side: {side}. Must be 'BUY' or 'SELL'")
            return False
        
        # Validate order type
        if order_type not in ['MARKET', 'LIMIT', 'STOP', 'STOP_MARKET']:
            logger.error(f"Invalid order type: {order_type}")
            return False
        
        # Validate quantity
        if quantity <= 0:
            logger.error(f"Invalid quantity: {quantity}. Must be positive")
            return False
        
        # Validate price for limit orders
        if order_type == 'LIMIT' and (price is None or price <= 0):
            logger.error(f"Invalid price for LIMIT order: {price}")
            return False
        
        # Check if symbol exists
        symbol_info = self.get_symbol_info(symbol)
        if not symbol_info:
            logger.error(f"Symbol {symbol} not found or not available")
            return False
        
        logger.info(f"Order validation passed for {symbol}")
        return True
    
    def place_market_order(self, symbol: str, side: str, quantity: float) -> Optional[Dict]:
        """
        Place a market order
        
        Args:
            symbol: Trading pair (e.g., 'BTCUSDT')
            side: 'BUY' or 'SELL'
            quantity: Order quantity
            
        Returns:
            Order response dict or None if failed
        """
        logger.info(f"Placing MARKET {side} order: {quantity} {symbol}")
        
        if not self.validate_order_params(symbol, side, 'MARKET', quantity):
            return None
        
        params = {
            'symbol': symbol,
            'side': side,
            'type': 'MARKET',
            'quantity': quantity
        }
        
        order = self._make_request('POST', '/fapi/v1/order', params=params, signed=True)
        
        if order:
            logger.info(f"[SUCCESS] Market order placed successfully!")
            logger.info(f"Order ID: {order.get('orderId')}")
            logger.info(f"Status: {order.get('status')}")
            logger.info(f"Executed Quantity: {order.get('executedQty', 'N/A')}")
            logger.info(f"Cumulative Quote Qty: {order.get('cumQuote', 'N/A')}")
        else:
            logger.error(f"[FAILED] Failed to place market order")
        
        return order
    
    def place_limit_order(self, symbol: str, side: str, quantity: float, 
                         price: float, time_in_force: str = 'GTC') -> Optional[Dict]:
        """
        Place a limit order
        
        Args:
            symbol: Trading pair (e.g., 'BTCUSDT')
            side: 'BUY' or 'SELL'
            quantity: Order quantity
            price: Limit price
            time_in_force: 'GTC' (Good Till Cancel), 'IOC' (Immediate or Cancel), 
                          'FOK' (Fill or Kill)
            
        Returns:
            Order response dict or None if failed
        """
        logger.info(f"Placing LIMIT {side} order: {quantity} {symbol} @ {price}")
        
        if not self.validate_order_params(symbol, side, 'LIMIT', quantity, price):
            return None
        
        params = {
            'symbol': symbol,
            'side': side,
            'type': 'LIMIT',
            'quantity': quantity,
            'price': price,
            'timeInForce': time_in_force
        }
        
        order = self._make_request('POST', '/fapi/v1/order', params=params, signed=True)
        
        if order:
            logger.info(f"[SUCCESS] Limit order placed successfully!")
            logger.info(f"Order ID: {order.get('orderId')}")
            logger.info(f"Status: {order.get('status')}")
            logger.info(f"Price: {order.get('price', 'N/A')}")
            logger.info(f"Quantity: {order.get('origQty', 'N/A')}")
        else:
            logger.error(f"[FAILED] Failed to place limit order")
        
        return order
    
    def place_stop_limit_order(self, symbol: str, side: str, quantity: float,
                              stop_price: float, limit_price: float, 
                              time_in_force: str = 'GTC') -> Optional[Dict]:
        """
        Place a stop-limit order (BONUS feature)
        
        Args:
            symbol: Trading pair
            side: 'BUY' or 'SELL'
            quantity: Order quantity
            stop_price: Stop/trigger price
            limit_price: Limit price after stop is triggered
            time_in_force: Order time in force
        """
        logger.info(f"Placing STOP_LIMIT {side} order: {quantity} {symbol} "
                   f"@ stop: {stop_price}, limit: {limit_price}")
        
        params = {
            'symbol': symbol,
            'side': side,
            'type': 'STOP',
            'quantity': quantity,
            'price': limit_price,
            'stopPrice': stop_price,
            'timeInForce': time_in_force
        }
        
        order = self._make_request('POST', '/fapi/v1/order', params=params, signed=True)
        
        if order:
            logger.info(f"[SUCCESS] Stop-limit order placed successfully!")
            logger.info(f"Order ID: {order.get('orderId')}")
            logger.info(f"Status: {order.get('status')}")
        else:
            logger.error(f"[FAILED] Failed to place stop-limit order")
        
        return order
    
    def get_order_status(self, symbol: str, order_id: int) -> Optional[Dict]:
        """Check status of an order"""
        logger.info(f"Checking order status: {order_id} for {symbol}")
        
        params = {
            'symbol': symbol,
            'orderId': order_id
        }
        
        order = self._make_request('GET', '/fapi/v1/order', params=params, signed=True)
        
        if order:
            logger.info(f"Order {order_id} status: {order.get('status')}")
            logger.info(f"Executed Quantity: {order.get('executedQty')}")
        
        return order
    
    def cancel_order(self, symbol: str, order_id: int) -> Optional[Dict]:
        """Cancel an open order"""
        logger.info(f"Cancelling order: {order_id} for {symbol}")
        
        params = {
            'symbol': symbol,
            'orderId': order_id
        }
        
        result = self._make_request('DELETE', '/fapi/v1/order', params=params, signed=True)
        
        if result:
            logger.info(f"[SUCCESS] Order {order_id} cancelled successfully")
        else:
            logger.error(f"[FAILED] Failed to cancel order {order_id}")
        
        return result
    
    def get_account_balance(self) -> Optional[Dict]:
        """Get account balance information"""
        logger.info("Fetching account balance...")
        
        account = self._make_request('GET', '/fapi/v2/account', signed=True)
        
        if account:
            logger.info("=" * 60)
            logger.info("ACCOUNT BALANCE:")
            logger.info(f"Total Wallet Balance: {account.get('totalWalletBalance')} USDT")
            logger.info(f"Available Balance: {account.get('availableBalance')} USDT")
            logger.info(f"Total Unrealized Profit: {account.get('totalUnrealizedProfit')} USDT")
            logger.info("=" * 60)
            
            # Show positions if any
            if 'positions' in account:
                positions = [p for p in account['positions'] if float(p.get('positionAmt', 0)) != 0]
                if positions:
                    logger.info("\nOPEN POSITIONS:")
                    for pos in positions:
                        logger.info(f"  {pos['symbol']}: {pos['positionAmt']} @ {pos['entryPrice']}")
        
        return account
    
    def get_current_price(self, symbol: str) -> Optional[float]:
        """Get current market price for a symbol"""
        logger.info(f"Fetching current price for {symbol}...")
        
        params = {'symbol': symbol}
        ticker = self._make_request('GET', '/fapi/v1/ticker/price', params=params)
        
        if ticker:
            price = float(ticker['price'])
            logger.info(f"Current price for {symbol}: ${price}")
            return price
        
        return None
    
    def get_open_orders(self, symbol: Optional[str] = None) -> Optional[list]:
        """Get all open orders"""
        logger.info("Fetching open orders...")
        
        params = {'symbol': symbol} if symbol else {}
        orders = self._make_request('GET', '/fapi/v1/openOrders', params=params, signed=True)
        
        if orders:
            if len(orders) == 0:
                logger.info("No open orders")
            else:
                logger.info(f"Found {len(orders)} open order(s)")
                for order in orders:
                    logger.info(f"  Order {order['orderId']}: {order['side']} {order['origQty']} "
                              f"{order['symbol']} @ {order.get('price', 'MARKET')}")
        
        return orders


def main():
    """Command-line interface for the trading bot"""
    print("=" * 60)
    print("BINANCE FUTURES TRADING BOT - TESTNET")
    print("=" * 60)
    
    # Get API credentials from environment variables
    api_key = os.getenv('BINANCE_API_KEY')
    api_secret = os.getenv('BINANCE_API_SECRET')
    
    # Check if credentials are available
    if not api_key or not api_secret:
        print("\n[WARNING] API credentials not found in environment variables!")
        print("\nPlease set the following environment variables:")
        print("  - BINANCE_API_KEY")
        print("  - BINANCE_API_SECRET")
        print("\nOr create a .env file with:")
        print("  BINANCE_API_KEY=your_api_key_here")
        print("  BINANCE_API_SECRET=your_api_secret_here")
        print("\n" + "=" * 60)
        
        # Fallback: ask for manual input
        use_manual = input("\nDo you want to enter credentials manually? (y/n): ").strip().lower()
        if use_manual == 'y':
            api_key = input("Enter your API Key: ").strip()
            api_secret = input("Enter your API Secret: ").strip()
            
            if not api_key or not api_secret:
                print("Error: API credentials are required!")
                return
        else:
            print("Exiting. Please set up your environment variables first.")
            return
    else:
        print(f"[SUCCESS] API credentials loaded from environment")
        print(f"   API Key: {api_key[:8]}...{api_key[-4:]}")
    
    try:
        # Initialize bot
        print("\nInitializing bot...")
        bot = BasicBot(api_key, api_secret, testnet=True)
        
        # Show account balance
        print("\n")
        bot.get_account_balance()
        
        while True:
            print("\n" + "=" * 60)
            print("AVAILABLE ACTIONS:")
            print("=" * 60)
            print("1. Place Market Order")
            print("2. Place Limit Order")
            print("3. Place Stop-Limit Order (Bonus)")
            print("4. Check Order Status")
            print("5. Cancel Order")
            print("6. Get Current Price")
            print("7. Get Account Balance")
            print("8. View Open Orders")
            print("9. Exit")
            print("=" * 60)
            
            choice = input("\n> Select an action (1-9): ").strip()
            
            if choice == '1':
                # Market Order
                print("\n--- MARKET ORDER ---")
                symbol = input("Enter symbol (e.g., BTCUSDT): ").strip().upper()
                side = input("Enter side (BUY/SELL): ").strip().upper()
                quantity = float(input("Enter quantity: ").strip())
                
                bot.place_market_order(symbol, side, quantity)
                
            elif choice == '2':
                # Limit Order
                print("\n--- LIMIT ORDER ---")
                symbol = input("Enter symbol (e.g., BTCUSDT): ").strip().upper()
                side = input("Enter side (BUY/SELL): ").strip().upper()
                quantity = float(input("Enter quantity: ").strip())
                price = float(input("Enter limit price: ").strip())
                
                bot.place_limit_order(symbol, side, quantity, price)
                
            elif choice == '3':
                # Stop-Limit Order
                print("\n--- STOP-LIMIT ORDER ---")
                symbol = input("Enter symbol (e.g., BTCUSDT): ").strip().upper()
                side = input("Enter side (BUY/SELL): ").strip().upper()
                quantity = float(input("Enter quantity: ").strip())
                stop_price = float(input("Enter stop price: ").strip())
                limit_price = float(input("Enter limit price: ").strip())
                
                bot.place_stop_limit_order(symbol, side, quantity, stop_price, limit_price)
                
            elif choice == '4':
                # Check Order Status
                print("\n--- CHECK ORDER STATUS ---")
                symbol = input("Enter symbol: ").strip().upper()
                order_id = int(input("Enter order ID: ").strip())
                
                bot.get_order_status(symbol, order_id)
                
            elif choice == '5':
                # Cancel Order
                print("\n--- CANCEL ORDER ---")
                symbol = input("Enter symbol: ").strip().upper()
                order_id = int(input("Enter order ID: ").strip())
                
                bot.cancel_order(symbol, order_id)
                
            elif choice == '6':
                # Get Current Price
                print("\n--- CURRENT PRICE ---")
                symbol = input("Enter symbol (e.g., BTCUSDT): ").strip().upper()
                bot.get_current_price(symbol)
                
            elif choice == '7':
                # Get Account Balance
                print("\n--- ACCOUNT BALANCE ---")
                bot.get_account_balance()
                
            elif choice == '8':
                # View Open Orders
                print("\n--- OPEN ORDERS ---")
                symbol = input("Enter symbol (or press Enter for all): ").strip().upper()
                bot.get_open_orders(symbol if symbol else None)
                
            elif choice == '9':
                print("\nExiting trading bot. Goodbye!")
                break
                
            else:
                print("[ERROR] Invalid choice. Please select 1-9.")
                
    except KeyboardInterrupt:
        print("\n\n[WARNING] Bot terminated by user.")
    except Exception as e:
        logger.error(f"Fatal error: {str(e)}")
        print(f"\n[ERROR] {str(e)}")


if __name__ == "__main__":
    main()