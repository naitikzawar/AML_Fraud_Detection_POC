import React, { useState } from 'react';
import axios from 'axios';
import { Play, Square } from 'lucide-react';
import LiveTransactionFeed from './components/LiveTransactionFeed';
import TransactionReview from './components/TransactionReview';

function App() {
  const [selectedTransaction, setSelectedTransaction] = useState(null);
  const [simulating, setSimulating] = useState(false);
  const [activeTab, setActiveTab] = useState('pending'); // 'pending', 'accepted', 'rejected'
  const [transactions, setTransactions] = useState({
    pending: [],
    accepted: [],
    rejected: []
  });

  const startSimulation = async () => {
    await axios.post('http://localhost:8000/api/start');
    setSimulating(true);
  };

  const stopSimulation = async () => {
    await axios.post('http://localhost:8000/api/stop');
    setSimulating(false);
  };

  const handleApproveAll = () => {
    if (selectedTransaction) {
      // Move from pending to accepted
      setTransactions(prev => ({
        ...prev,
        pending: prev.pending.filter(t => t.user_id !== selectedTransaction.user_id),
        accepted: [...prev.accepted, { ...selectedTransaction, review_status: 'accepted' }]
      }));
      setSelectedTransaction(null);
    }
  };

  const handleRejectAll = () => {
    if (selectedTransaction) {
      // Move from pending to rejected
      setTransactions(prev => ({
        ...prev,
        pending: prev.pending.filter(t => t.user_id !== selectedTransaction.user_id),
        rejected: [...prev.rejected, { ...selectedTransaction, review_status: 'rejected' }]
      }));
      setSelectedTransaction(null);
    }
  };

  return (
    <div className="min-h-screen bg-black text-white font-sans flex flex-col">
      {/* Header */}
      <header className="bg-betway-dark border-b border-betway-green h-16 flex items-center px-6 justify-between shadow-lg z-10">
        <div className="flex items-center gap-2">
          <img src="/betway-logo-png.png" alt="Betway" className="h-8" />
          <div className="h-6 w-px bg-gray-600 mx-4"></div>
          <h1 className="text-lg font-medium text-gray-300">Withdraw Approval Portal</h1>
        </div>

        <div className="flex items-center gap-4">
          {/* Tabs */}
          <div className="flex gap-2 bg-betway-gray/30 rounded-lg p-1">
            <button
              onClick={() => setActiveTab('pending')}
              className={`px-4 py-1.5 rounded text-sm font-medium transition-all ${activeTab === 'pending'
                ? 'bg-yellow-500/20 text-yellow-500'
                : 'text-gray-400 hover:text-white'
                }`}
            >
              Pending ({transactions.pending.length})
            </button>
            <button
              onClick={() => setActiveTab('accepted')}
              className={`px-4 py-1.5 rounded text-sm font-medium transition-all ${activeTab === 'accepted'
                ? 'bg-green-500/20 text-green-500'
                : 'text-gray-400 hover:text-white'
                }`}
            >
              Accepted ({transactions.accepted.length})
            </button>
            <button
              onClick={() => setActiveTab('rejected')}
              className={`px-4 py-1.5 rounded text-sm font-medium transition-all ${activeTab === 'rejected'
                ? 'bg-red-500/20 text-red-500'
                : 'text-gray-400 hover:text-white'
                }`}
            >
              Rejected ({transactions.rejected.length})
            </button>
          </div>

          {!simulating ? (
            <button
              onClick={startSimulation}
              className="bg-betway-green hover:bg-green-600 text-black font-bold py-2 px-4 rounded flex items-center gap-2 transition-all"
            >
              <Play className="w-4 h-4" /> Start Simulation
            </button>
          ) : (
            <button
              onClick={stopSimulation}
              className="bg-red-600 hover:bg-red-700 text-white font-bold py-2 px-4 rounded flex items-center gap-2 transition-all"
            >
              <Square className="w-4 h-4" /> Stop Simulation
            </button>
          )}
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 p-6 grid grid-cols-12 gap-6 overflow-hidden" style={{ height: 'calc(100vh - 4rem)' }}>
        {/* Left: Live Feed */}
        <div className="col-span-4 h-full">
          <LiveTransactionFeed
            onSelect={setSelectedTransaction}
            selectedId={selectedTransaction?.user_id}
            onTransactionUpdate={setTransactions}
            activeTab={activeTab}
            transactions={transactions}
          />
        </div>

        {/* Right: Transaction Review */}
        <div className="col-span-8 h-full">
          <TransactionReview
            transaction={selectedTransaction}
            onApproveAll={handleApproveAll}
            onRejectAll={handleRejectAll}
          />
        </div>
      </main>
    </div>
  );
}

export default App;
