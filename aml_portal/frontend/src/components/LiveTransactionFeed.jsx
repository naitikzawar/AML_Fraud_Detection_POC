import React, { useEffect, useState, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { ShieldAlert, Activity, Clock } from 'lucide-react';
import clsx from 'clsx';

// The component is designed to take its height from its parent via 'h-full'.
const LiveTransactionFeed = ({ onSelect, selectedId, onTransactionUpdate, activeTab, transactions }) => {
    const ws = useRef(null);

    useEffect(() => {
        // Set up WebSocket connection
        ws.current = new WebSocket('ws://localhost:8000/ws/transactions');

        ws.current.onmessage = (event) => {
            const tx = JSON.parse(event.data);
            // Force status to pending for manual review workflow
            tx.status = 'pending';

            // Add to pending transactions
            onTransactionUpdate(prev => ({
                ...prev,
                pending: [tx, ...prev.pending].slice(0, 100) // Keep last 100
            }));
        };

        return () => {
            if (ws.current) ws.current.close();
        };
    }, [onTransactionUpdate]);

    const getRiskColor = (prob) => {
        if (prob > 0.8) return 'border-l-red-500 bg-red-500/10';
        if (prob > 0.5) return 'border-l-orange-500 bg-orange-500/10';
        if (prob > 0.2) return 'border-l-yellow-500 bg-yellow-500/10';
        return 'border-l-green-500 bg-green-500/10';
    };

    // Get transactions for active tab
    const displayTransactions = transactions[activeTab] || [];

    // The outer div uses 'flex flex-col h-full' to ensure the content is stacked vertically 
    // and the component takes the full height of its parent.
    return (
        <div className="bg-betway-dark border border-betway-gray rounded-lg h-full flex flex-col overflow-hidden">
            {/* Header: flex-shrink-0 prevents it from shrinking */}
            <div className="flex items-center justify-between p-4 border-b border-betway-gray flex-shrink-0">
                <h2 className="text-lg font-bold text-betway-text flex items-center gap-2">
                    <Activity className="w-5 h-5 text-betway-green" />
                    {activeTab === 'pending' ? 'Live Queue' : activeTab === 'accepted' ? 'Accepted' : 'Rejected'}
                </h2>
                {activeTab === 'pending' && (
                    <span className="text-xs text-betway-muted animate-pulse">● Live</span>
                )}
            </div>

            {/* Transaction List: 
                - flex-1: Allows this div to take up all remaining vertical space.
                - overflow-y-auto: **This is the critical class** that enables vertical scrolling 
                  when the content height exceeds the container's height.
            */}
            <div className="flex-1 overflow-y-auto p-4 space-y-2">
                <AnimatePresence initial={false}>
                    {displayTransactions.map((tx) => (
                        <motion.div
                            key={`${tx.user_id}-${tx.timestamp}`}
                            initial={{ opacity: 0, x: -20 }}
                            animate={{ opacity: 1, x: 0 }}
                            onClick={() => onSelect(tx)}
                            className={clsx(
                                "p-3 rounded border-l-4 cursor-pointer transition-all hover:bg-betway-gray/40",
                                getRiskColor(tx.fraud_prob || tx.fraud_probability || 0),
                                selectedId === tx.user_id ? "ring-1 ring-betway-green" : "border-betway-gray/30"
                            )}
                        >
                            <div className="flex items-center justify-between">
                                <div className="flex items-center gap-3">
                                    <div className="bg-black/20 p-2 rounded-full">
                                        <Clock className="w-4 h-4 text-betway-muted" />
                                    </div>
                                    <div>
                                        <div className="text-sm font-medium text-white font-mono">
                                            {tx.user_id.slice(0, 8)}...
                                        </div>
                                        <div className="text-xs text-betway-muted">
                                            {tx.country} • {(tx.amount || tx.total_withdrawn || 0).toFixed(2)} ZAR
                                        </div>
                                    </div>
                                </div>
                                <div className="text-right">
                                    <div className="text-xs font-bold text-white">
                                        {(tx.fraud_prob || tx.fraud_probability || 0) > 0 ? `${((tx.fraud_prob || tx.fraud_probability) * 100).toFixed(0)}% Risk` : 'Pending'}
                                    </div>
                                    <div className="text-[10px] text-betway-muted">
                                        {new Date(tx.timestamp).toLocaleTimeString()}
                                    </div>
                                </div>
                            </div>
                        </motion.div>
                    ))}
                </AnimatePresence>
                {displayTransactions.length === 0 && (
                    <div className="text-center text-betway-muted py-10 text-sm">
                        {activeTab === 'pending' ? 'Waiting for transactions...' : `No ${activeTab} transactions.`}
                    </div>
                )}
            </div>
        </div>
    );
};

export default LiveTransactionFeed;