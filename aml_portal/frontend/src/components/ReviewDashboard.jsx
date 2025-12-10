import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { Search, AlertTriangle, CheckCircle, XCircle } from 'lucide-react';

const ReviewDashboard = ({ onSelectUser }) => {
    const [flaggedUsers, setFlaggedUsers] = useState([]);
    const [filter, setFilter] = useState('');

    const fetchFlagged = async () => {
        try {
            const res = await axios.get('http://localhost:8000/api/flagged');
            setFlaggedUsers(res.data);
        } catch (err) {
            console.error(err);
        }
    };

    useEffect(() => {
        fetchFlagged();
        const interval = setInterval(fetchFlagged, 2000); // Poll every 2s
        return () => clearInterval(interval);
    }, []);

    const filteredUsers = flaggedUsers.filter(u =>
        u.user_id.toLowerCase().includes(filter.toLowerCase()) ||
        (u.country && u.country.toLowerCase().includes(filter.toLowerCase()))
    );

    const getRiskColor = (prob) => {
        if (prob > 0.8) return 'text-red-500';
        if (prob > 0.5) return 'text-orange-500';
        if (prob > 0.2) return 'text-yellow-500';
        return 'text-green-500';
    };

    const getRiskBg = (prob) => {
        if (prob > 0.8) return 'border-l-4 border-l-red-500 bg-red-500/10';
        if (prob > 0.5) return 'border-l-4 border-l-orange-500 bg-orange-500/10';
        if (prob > 0.2) return 'border-l-4 border-l-yellow-500 bg-yellow-500/10';
        return 'border-l-4 border-l-green-500 bg-green-500/10';
    };

    return (
        <div className="bg-betway-dark border border-betway-gray rounded-lg p-4 h-full flex flex-col">
            <div className="flex items-center justify-between mb-4 border-b border-betway-gray pb-2">
                <h2 className="text-lg font-bold text-betway-text flex items-center gap-2">
                    <AlertTriangle className="w-5 h-5 text-yellow-500" />
                    Review Needed
                </h2>
                <div className="relative">
                    <Search className="w-4 h-4 absolute left-3 top-1/2 transform -translate-y-1/2 text-betway-muted" />
                    <input
                        type="text"
                        placeholder="Search User ID..."
                        className="bg-betway-gray text-sm text-white pl-9 pr-3 py-1 rounded border border-gray-700 focus:border-betway-green outline-none"
                        value={filter}
                        onChange={(e) => setFilter(e.target.value)}
                    />
                </div>
            </div>

            <div className="flex-1 overflow-y-auto">
                <table className="w-full text-left text-sm border-separate border-spacing-y-2">
                    <thead className="text-betway-muted border-b border-betway-gray">
                        <tr>
                            <th className="pb-2 pl-2">User ID</th>
                            <th className="pb-2">Risk</th>
                            <th className="pb-2">Amount</th>
                            <th className="pb-2">Status</th>
                            <th className="pb-2">Action</th>
                        </tr>
                    </thead>
                    <tbody>
                        {filteredUsers.map((user) => (
                            <tr key={user.user_id} className={`hover:bg-betway-gray/30 transition-colors ${getRiskBg(user.fraud_probability)}`}>
                                <td className="py-3 pl-2 font-mono text-xs text-gray-300">
                                    {user.user_id.slice(0, 8)}...
                                </td>
                                <td className="py-3">
                                    <span className={`font-bold ${getRiskColor(user.fraud_probability)}`}>
                                        {(user.fraud_probability * 100).toFixed(1)}%
                                    </span>
                                </td>
                                <td className="py-3 text-white">
                                    {user.amount.toFixed(2)}
                                </td>
                                <td className="py-3">
                                    <span className={`px-2 py-0.5 rounded text-xs ${user.review_status === 'pending' ? 'bg-yellow-500/20 text-yellow-500' :
                                        user.review_status === 'approved' ? 'bg-green-500/20 text-green-500' :
                                            'bg-red-500/20 text-red-500'
                                        }`}>
                                        {user.review_status}
                                    </span>
                                </td>
                                <td className="py-3">
                                    <button
                                        onClick={() => onSelectUser(user.user_id)}
                                        className="text-betway-green hover:underline text-xs"
                                    >
                                        Review
                                    </button>
                                </td>
                            </tr>
                        ))}
                    </tbody>
                </table>
                {filteredUsers.length === 0 && (
                    <div className="text-center text-betway-muted py-8">
                        No flagged transactions found.
                    </div>
                )}
            </div>
        </div>
    );
};

export default ReviewDashboard;
