import React, { useState, useEffect } from 'react';
import { TrendingUp, TrendingDown, RefreshCw, DollarSign, Activity, AlertCircle, CheckCircle, XCircle } from 'lucide-react';

const API_BASE_URL = 'http://localhost:5000/api';

export default function TradingBotUI() {
  const [isConnected, setIsConnected] = useState(false);
  const [accountBalance, setAccountBalance] = useState(null);
  const [currentPrice, setCurrentPrice] = useState(null);
  const [openOrders, setOpenOrders] = useState([]);
  const [activeTab, setActiveTab] = useState('market');
  const [loading, setLoading] = useState({});
  const [notification, setNotification] = useState(null);

  const [marketForm, setMarketForm] = useState({ symbol: 'BTCUSDT', side: 'BUY', quantity: '' });
  const [limitForm, setLimitForm] = useState({ symbol: 'BTCUSDT', side: 'BUY', quantity: '', price: '' });
  const [stopLimitForm, setStopLimitForm] = useState({ symbol: 'BTCUSDT', side: 'BUY', quantity: '', stopPrice: '', limitPrice: '' });
  const [priceCheckSymbol, setPriceCheckSymbol] = useState('BTCUSDT');

  const showNotification = (message, type = 'info') => {
    setNotification({ message, type });
    setTimeout(() => setNotification(null), 5000);
  };

  const apiCall = async (endpoint, method = 'GET', body = null) => {
    try {
      const options = {
        method,
        headers: { 'Content-Type': 'application/json' }
      };
      if (body) options.body = JSON.stringify(body);

      const response = await fetch(`${API_BASE_URL}${endpoint}`, options);
      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Request failed');
      }

      return data;
    } catch (error) {
      showNotification(error.message, 'error');
      throw error;
    }
  };

  const fetchAccountBalance = async () => {
    setLoading(prev => ({ ...prev, balance: true }));
    try {
      const data = await apiCall('/account/balance');
      setAccountBalance(data);
      setIsConnected(true);
      showNotification('Account balance updated', 'success');
    } catch (error) {
      setIsConnected(false);
    } finally {
      setLoading(prev => ({ ...prev, balance: false }));
    }
  };

  const fetchCurrentPrice = async (symbol) => {
    setLoading(prev => ({ ...prev, price: true }));
    try {
      const data = await apiCall(`/price/${symbol || priceCheckSymbol}`);
      setCurrentPrice(data);
      showNotification(`Price updated for ${symbol || priceCheckSymbol}`, 'success');
    } catch (error) {
      // Error already shown
    } finally {
      setLoading(prev => ({ ...prev, price: false }));
    }
  };

  const fetchOpenOrders = async (symbol = null) => {
    setLoading(prev => ({ ...prev, orders: true }));
    try {
      const endpoint = symbol ? `/orders/open?symbol=${symbol}` : '/orders/open';
      const data = await apiCall(endpoint);
      setOpenOrders(data.orders || []);
    } catch (error) {
      // Error already shown
    } finally {
      setLoading(prev => ({ ...prev, orders: false }));
    }
  };

  const placeMarketOrder = async () => {
    setLoading(prev => ({ ...prev, marketOrder: true }));
    try {
      const data = await apiCall('/order/market', 'POST', marketForm);
      showNotification(`Market order placed successfully! Order ID: ${data.order.orderId}`, 'success');
      setMarketForm({ ...marketForm, quantity: '' });
      fetchAccountBalance();
      fetchOpenOrders();
    } catch (error) {
      // Error already shown
    } finally {
      setLoading(prev => ({ ...prev, marketOrder: false }));
    }
  };

  const placeLimitOrder = async () => {
    setLoading(prev => ({ ...prev, limitOrder: true }));
    try {
      const data = await apiCall('/order/limit', 'POST', limitForm);
      showNotification(`Limit order placed successfully! Order ID: ${data.order.orderId}`, 'success');
      setLimitForm({ ...limitForm, quantity: '', price: '' });
      fetchAccountBalance();
      fetchOpenOrders();
    } catch (error) {
      // Error already shown
    } finally {
      setLoading(prev => ({ ...prev, limitOrder: false }));
    }
  };

  const placeStopLimitOrder = async () => {
    setLoading(prev => ({ ...prev, stopLimitOrder: true }));
    try {
      const data = await apiCall('/order/stop-limit', 'POST', {
        symbol: stopLimitForm.symbol,
        side: stopLimitForm.side,
        quantity: parseFloat(stopLimitForm.quantity),
        stop_price: parseFloat(stopLimitForm.stopPrice),
        limit_price: parseFloat(stopLimitForm.limitPrice)
      });
      showNotification(`Stop-limit order placed successfully! Order ID: ${data.order.orderId}`, 'success');
      setStopLimitForm({ ...stopLimitForm, quantity: '', stopPrice: '', limitPrice: '' });
      fetchAccountBalance();
      fetchOpenOrders();
    } catch (error) {
      // Error already shown
    } finally {
      setLoading(prev => ({ ...prev, stopLimitOrder: false }));
    }
  };

  const cancelOrder = async (symbol, orderId) => {
    if (!window.confirm(`Cancel order ${orderId}?`)) return;
    
    setLoading(prev => ({ ...prev, [`cancel-${orderId}`]: true }));
    try {
      await apiCall('/order/cancel', 'DELETE', { symbol, order_id: orderId });
      showNotification(`Order ${orderId} cancelled successfully`, 'success');
      fetchOpenOrders();
      fetchAccountBalance();
    } catch (error) {
      // Error already shown
    } finally {
      setLoading(prev => ({ ...prev, [`cancel-${orderId}`]: false }));
    }
  };

  useEffect(() => {
    fetchAccountBalance();
    fetchOpenOrders();
    const interval = setInterval(() => {
      fetchAccountBalance();
      fetchOpenOrders();
    }, 30000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 text-white p-6">
      {notification && (
        <div className={`fixed top-4 right-4 z-50 flex items-center gap-2 px-4 py-3 rounded-lg shadow-lg ${
          notification.type === 'success' ? 'bg-green-600' :
          notification.type === 'error' ? 'bg-red-600' : 'bg-blue-600'
        } transition-all duration-300`}>
          {notification.type === 'success' && <CheckCircle size={20} />}
          {notification.type === 'error' && <XCircle size={20} />}
          {notification.type === 'info' && <AlertCircle size={20} />}
          <span>{notification.message}</span>
        </div>
      )}

      <div className="max-w-7xl mx-auto">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-4xl font-bold bg-gradient-to-r from-blue-400 to-purple-400 bg-clip-text text-transparent">
              Binance Futures Trading Bot
            </h1>
            <p className="text-slate-400 mt-2">Testnet Environment</p>
          </div>
          <div className="flex items-center gap-3">
            <div className={`flex items-center gap-2 px-4 py-2 rounded-full ${
              isConnected ? 'bg-green-500/20 text-green-400' : 'bg-red-500/20 text-red-400'
            }`}>
              <div className={`w-2 h-2 rounded-full ${isConnected ? 'bg-green-400' : 'bg-red-400'}`} />
              {isConnected ? 'Connected' : 'Disconnected'}
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
          <div className="bg-slate-800/50 backdrop-blur rounded-xl p-6 border border-slate-700/50">
            <div className="flex items-center justify-between mb-4">
              <span className="text-slate-400">Total Balance</span>
              <DollarSign className="text-blue-400" size={24} />
            </div>
            <div className="text-3xl font-bold">
              {accountBalance ? `$${parseFloat(accountBalance.totalWalletBalance).toFixed(2)}` : '---'}
            </div>
            <div className="text-sm text-slate-400 mt-2">USDT</div>
          </div>

          <div className="bg-slate-800/50 backdrop-blur rounded-xl p-6 border border-slate-700/50">
            <div className="flex items-center justify-between mb-4">
              <span className="text-slate-400">Available Balance</span>
              <Activity className="text-green-400" size={24} />
            </div>
            <div className="text-3xl font-bold">
              {accountBalance ? `$${parseFloat(accountBalance.availableBalance).toFixed(2)}` : '---'}
            </div>
            <div className="text-sm text-slate-400 mt-2">USDT</div>
          </div>

          <div className="bg-slate-800/50 backdrop-blur rounded-xl p-6 border border-slate-700/50">
            <div className="flex items-center justify-between mb-4">
              <span className="text-slate-400">Unrealized P&L</span>
              <TrendingUp className="text-purple-400" size={24} />
            </div>
            <div className={`text-3xl font-bold ${
              accountBalance && parseFloat(accountBalance.totalUnrealizedProfit) >= 0 ? 'text-green-400' : 'text-red-400'
            }`}>
              {accountBalance ? `$${parseFloat(accountBalance.totalUnrealizedProfit).toFixed(2)}` : '---'}
            </div>
            <div className="text-sm text-slate-400 mt-2">USDT</div>
          </div>
        </div>

        <div className="bg-slate-800/50 backdrop-blur rounded-xl p-6 border border-slate-700/50 mb-8">
          <h2 className="text-xl font-bold mb-4">Price Checker</h2>
          <div className="flex gap-4">
            <input
              type="text"
              value={priceCheckSymbol}
              onChange={(e) => setPriceCheckSymbol(e.target.value.toUpperCase())}
              placeholder="Symbol (e.g., BTCUSDT)"
              className="flex-1 px-4 py-3 bg-slate-900/50 border border-slate-600 rounded-lg focus:outline-none focus:border-blue-500"
            />
            <button
              onClick={() => fetchCurrentPrice()}
              disabled={loading.price}
              className="px-6 py-3 bg-blue-600 hover:bg-blue-700 disabled:bg-slate-700 disabled:cursor-not-allowed rounded-lg font-medium transition-colors flex items-center gap-2"
            >
              {loading.price ? <RefreshCw size={20} className="animate-spin" /> : <RefreshCw size={20} />}
              Check Price
            </button>
          </div>
          {currentPrice && (
            <div className="mt-4 p-4 bg-slate-900/50 rounded-lg">
              <div className="text-sm text-slate-400">{currentPrice.symbol}</div>
              <div className="text-2xl font-bold text-green-400">${parseFloat(currentPrice.price).toFixed(2)}</div>
            </div>
          )}
        </div>

        <div className="bg-slate-800/50 backdrop-blur rounded-xl border border-slate-700/50 overflow-hidden mb-8">
          <div className="flex border-b border-slate-700/50">
            <button
              onClick={() => setActiveTab('market')}
              className={`flex-1 px-6 py-4 font-medium transition-colors ${
                activeTab === 'market' ? 'bg-slate-700/50 text-white border-b-2 border-blue-500' : 'text-slate-400 hover:text-white'
              }`}
            >
              Market Order
            </button>
            <button
              onClick={() => setActiveTab('limit')}
              className={`flex-1 px-6 py-4 font-medium transition-colors ${
                activeTab === 'limit' ? 'bg-slate-700/50 text-white border-b-2 border-blue-500' : 'text-slate-400 hover:text-white'
              }`}
            >
              Limit Order
            </button>
            <button
              onClick={() => setActiveTab('stopLimit')}
              className={`flex-1 px-6 py-4 font-medium transition-colors ${
                activeTab === 'stopLimit' ? 'bg-slate-700/50 text-white border-b-2 border-blue-500' : 'text-slate-400 hover:text-white'
              }`}
            >
              Stop-Limit Order
            </button>
          </div>

          <div className="p-6">
            {activeTab === 'market' && (
              <div className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm font-medium text-slate-400 mb-2">Symbol</label>
                    <input
                      type="text"
                      value={marketForm.symbol}
                      onChange={(e) => setMarketForm({ ...marketForm, symbol: e.target.value.toUpperCase() })}
                      className="w-full px-4 py-3 bg-slate-900/50 border border-slate-600 rounded-lg focus:outline-none focus:border-blue-500"
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-slate-400 mb-2">Side</label>
                    <select
                      value={marketForm.side}
                      onChange={(e) => setMarketForm({ ...marketForm, side: e.target.value })}
                      className="w-full px-4 py-3 bg-slate-900/50 border border-slate-600 rounded-lg focus:outline-none focus:border-blue-500"
                    >
                      <option value="BUY">BUY</option>
                      <option value="SELL">SELL</option>
                    </select>
                  </div>
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-400 mb-2">Quantity</label>
                  <input
                    type="number"
                    step="any"
                    value={marketForm.quantity}
                    onChange={(e) => setMarketForm({ ...marketForm, quantity: e.target.value })}
                    className="w-full px-4 py-3 bg-slate-900/50 border border-slate-600 rounded-lg focus:outline-none focus:border-blue-500"
                  />
                </div>
                <button
                  onClick={placeMarketOrder}
                  disabled={loading.marketOrder}
                  className={`w-full px-6 py-3 rounded-lg font-medium transition-colors flex items-center justify-center gap-2 ${
                    marketForm.side === 'BUY' 
                      ? 'bg-green-600 hover:bg-green-700' 
                      : 'bg-red-600 hover:bg-red-700'
                  } disabled:bg-slate-700 disabled:cursor-not-allowed`}
                >
                  {loading.marketOrder ? (
                    <>
                      <RefreshCw size={20} className="animate-spin" />
                      Processing...
                    </>
                  ) : (
                    <>
                      {marketForm.side === 'BUY' ? <TrendingUp size={20} /> : <TrendingDown size={20} />}
                      Place Market {marketForm.side} Order
                    </>
                  )}
                </button>
              </div>
            )}

            {activeTab === 'limit' && (
              <div className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm font-medium text-slate-400 mb-2">Symbol</label>
                    <input
                      type="text"
                      value={limitForm.symbol}
                      onChange={(e) => setLimitForm({ ...limitForm, symbol: e.target.value.toUpperCase() })}
                      className="w-full px-4 py-3 bg-slate-900/50 border border-slate-600 rounded-lg focus:outline-none focus:border-blue-500"
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-slate-400 mb-2">Side</label>
                    <select
                      value={limitForm.side}
                      onChange={(e) => setLimitForm({ ...limitForm, side: e.target.value })}
                      className="w-full px-4 py-3 bg-slate-900/50 border border-slate-600 rounded-lg focus:outline-none focus:border-blue-500"
                    >
                      <option value="BUY">BUY</option>
                      <option value="SELL">SELL</option>
                    </select>
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm font-medium text-slate-400 mb-2">Quantity</label>
                    <input
                      type="number"
                      step="any"
                      value={limitForm.quantity}
                      onChange={(e) => setLimitForm({ ...limitForm, quantity: e.target.value })}
                      className="w-full px-4 py-3 bg-slate-900/50 border border-slate-600 rounded-lg focus:outline-none focus:border-blue-500"
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-slate-400 mb-2">Limit Price</label>
                    <input
                      type="number"
                      step="any"
                      value={limitForm.price}
                      onChange={(e) => setLimitForm({ ...limitForm, price: e.target.value })}
                      className="w-full px-4 py-3 bg-slate-900/50 border border-slate-600 rounded-lg focus:outline-none focus:border-blue-500"
                    />
                  </div>
                </div>
                <button
                  onClick={placeLimitOrder}
                  disabled={loading.limitOrder}
                  className={`w-full px-6 py-3 rounded-lg font-medium transition-colors flex items-center justify-center gap-2 ${
                    limitForm.side === 'BUY' 
                      ? 'bg-green-600 hover:bg-green-700' 
                      : 'bg-red-600 hover:bg-red-700'
                  } disabled:bg-slate-700 disabled:cursor-not-allowed`}
                >
                  {loading.limitOrder ? (
                    <>
                      <RefreshCw size={20} className="animate-spin" />
                      Processing...
                    </>
                  ) : (
                    <>
                      {limitForm.side === 'BUY' ? <TrendingUp size={20} /> : <TrendingDown size={20} />}
                      Place Limit {limitForm.side} Order
                    </>
                  )}
                </button>
              </div>
            )}

            {activeTab === 'stopLimit' && (
              <div className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm font-medium text-slate-400 mb-2">Symbol</label>
                    <input
                      type="text"
                      value={stopLimitForm.symbol}
                      onChange={(e) => setStopLimitForm({ ...stopLimitForm, symbol: e.target.value.toUpperCase() })}
                      className="w-full px-4 py-3 bg-slate-900/50 border border-slate-600 rounded-lg focus:outline-none focus:border-blue-500"
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-slate-400 mb-2">Side</label>
                    <select
                      value={stopLimitForm.side}
                      onChange={(e) => setStopLimitForm({ ...stopLimitForm, side: e.target.value })}
                      className="w-full px-4 py-3 bg-slate-900/50 border border-slate-600 rounded-lg focus:outline-none focus:border-blue-500"
                    >
                      <option value="BUY">BUY</option>
                      <option value="SELL">SELL</option>
                    </select>
                  </div>
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-400 mb-2">Quantity</label>
                  <input
                    type="number"
                    step="any"
                    value={stopLimitForm.quantity}
                    onChange={(e) => setStopLimitForm({ ...stopLimitForm, quantity: e.target.value })}
                    className="w-full px-4 py-3 bg-slate-900/50 border border-slate-600 rounded-lg focus:outline-none focus:border-blue-500"
                  />
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm font-medium text-slate-400 mb-2">Stop Price</label>
                    <input
                      type="number"
                      step="any"
                      value={stopLimitForm.stopPrice}
                      onChange={(e) => setStopLimitForm({ ...stopLimitForm, stopPrice: e.target.value })}
                      className="w-full px-4 py-3 bg-slate-900/50 border border-slate-600 rounded-lg focus:outline-none focus:border-blue-500"
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-slate-400 mb-2">Limit Price</label>
                    <input
                      type="number"
                      step="any"
                      value={stopLimitForm.limitPrice}
                      onChange={(e) => setStopLimitForm({ ...stopLimitForm, limitPrice: e.target.value })}
                      className="w-full px-4 py-3 bg-slate-900/50 border border-slate-600 rounded-lg focus:outline-none focus:border-blue-500"
                    />
                  </div>
                </div>
                <button
                  onClick={placeStopLimitOrder}
                  disabled={loading.stopLimitOrder}
                  className={`w-full px-6 py-3 rounded-lg font-medium transition-colors flex items-center justify-center gap-2 ${
                    stopLimitForm.side === 'BUY' 
                      ? 'bg-green-600 hover:bg-green-700' 
                      : 'bg-red-600 hover:bg-red-700'
                  } disabled:bg-slate-700 disabled:cursor-not-allowed`}
                >
                  {loading.stopLimitOrder ? (
                    <>
                      <RefreshCw size={20} className="animate-spin" />
                      Processing...
                    </>
                  ) : (
                    <>
                      {stopLimitForm.side === 'BUY' ? <TrendingUp size={20} /> : <TrendingDown size={20} />}
                      Place Stop-Limit {stopLimitForm.side} Order
                    </>
                  )}
                </button>
              </div>
            )}
          </div>
        </div>

        <div className="bg-slate-800/50 backdrop-blur rounded-xl p-6 border border-slate-700/50">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-xl font-bold">Open Orders</h2>
            <button
              onClick={() => fetchOpenOrders()}
              disabled={loading.orders}
              className="px-4 py-2 bg-slate-700 hover:bg-slate-600 rounded-lg transition-colors flex items-center gap-2"
            >
              <RefreshCw size={16} className={loading.orders ? 'animate-spin' : ''} />
              Refresh
            </button>
          </div>
          
          {openOrders.length === 0 ? (
            <div className="text-center py-8 text-slate-400">
              No open orders
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="text-left text-slate-400 border-b border-slate-700">
                    <th className="pb-3">Order ID</th>
                    <th className="pb-3">Symbol</th>
                    <th className="pb-3">Side</th>
                    <th className="pb-3">Type</th>
                    <th className="pb-3">Quantity</th>
                    <th className="pb-3">Price</th>
                    <th className="pb-3">Status</th>
                    <th className="pb-3">Action</th>
                  </tr>
                </thead>
                <tbody>
                  {openOrders.map((order) => (
                    <tr key={order.orderId} className="border-b border-slate-700/50">
                      <td className="py-3 text-slate-300">{order.orderId}</td>
                      <td className="py-3 font-medium">{order.symbol}</td>
                      <td className="py-3">
                        <span className={`px-2 py-1 rounded text-sm ${
                          order.side === 'BUY' ? 'bg-green-500/20 text-green-400' : 'bg-red-500/20 text-red-400'
                        }`}>
                          {order.side}
                        </span>
                      </td>
                      <td className="py-3 text-slate-300">{order.type}</td>
                      <td className="py-3 text-slate-300">{order.origQty}</td>
                      <td className="py-3 text-slate-300">{order.price || 'MARKET'}</td>
                      <td className="py-3">
                        <span className="px-2 py-1 rounded text-sm bg-yellow-500/20 text-yellow-400">
                          {order.status}
                        </span>
                      </td>
                      <td className="py-3">
                        <button
                          onClick={() => cancelOrder(order.symbol, order.orderId)}
                          disabled={loading[`cancel-${order.orderId}`]}
                          className="px-3 py-1 bg-red-600 hover:bg-red-700 disabled:bg-slate-700 rounded text-sm transition-colors"
                        >
                          {loading[`cancel-${order.orderId}`] ? 'Cancelling...' : 'Cancel'}
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}