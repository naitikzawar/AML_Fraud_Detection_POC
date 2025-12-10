import React, { useEffect, useState } from 'react';
import axios from 'axios';
import { X, Check, Ban, User, DollarSign, TrendingUp, AlertTriangle, CheckCircle } from 'lucide-react';

const UserDetail = ({ userId, onClose }) => {
    const [user, setUser] = useState(null);
    const [loading, setLoading] = useState(true);

    const [reviewSteps, setReviewSteps] = useState(null);

    // Helper to generate mock steps based on fraud probability
    const generateReviewSteps = (user) => {
        const prob = user.fraud_probability;
        const isHighRisk = prob > 0.8;
        const isMediumRisk = prob > 0.5;

        return [
            {
                id: 1,
                title: "Automated Compliance & Bonus Engine",
                subtitle: "The Rules Check",
                status: isHighRisk ? 'warning' : 'pass',
                checks: [
                    { name: "Bonus Verification", status: isHighRisk ? "Failed (Wagering not met)" : "Passed" },
                    { name: "Balance Separation", status: "Passed" },
                    { name: "Terms Adherence", status: "Passed" }
                ],
                humanDecision: null // 'accept' | 'reject'
            },
            {
                id: 2,
                title: "Risk & Gameplay Audit",
                subtitle: "The Fair Play Check",
                status: isMediumRisk || isHighRisk ? 'warning' : 'pass',
                checks: [
                    { name: "Arbitrage Betting", status: "Passed" },
                    { name: "Syndicate Checks", status: isMediumRisk ? "Flagged (Suspicious Pattern)" : "Passed" },
                    { name: "Match-Fixing Flags", status: "Passed" }
                ],
                humanDecision: null
            },
            {
                id: 3,
                title: "Payments & FICA Verification",
                subtitle: "The Identity & Ownership Check",
                status: 'pass', // Usually manual, assuming pass for mock unless very high risk
                checks: [
                    { name: "Payment Method Verification", status: "Passed" },
                    { name: "Closed Loop Policy", status: "Passed" },
                    { name: "Third-Party Payments", status: "Passed" }
                ],
                humanDecision: null
            }
        ];
    };

    useEffect(() => {
        const fetchUser = async () => {
            try {
                const res = await axios.get(`http://localhost:8000/api/users/${userId}`);
                setUser(res.data);
                setReviewSteps(generateReviewSteps(res.data));
            } catch (err) {
                console.error(err);
            } finally {
                setLoading(false);
            }
        };
        if (userId) fetchUser();
    }, [userId]);

    const handleAction = async (action) => {
        try {
            await axios.post(`http://localhost:8000/api/review/${userId}?action=${action}`);
            onClose(); // Close modal on success
        } catch (err) {
            alert("Action failed");
        }
    };

    if (!userId) return null;

    return (
        <div className="fixed inset-0 bg-black/80 backdrop-blur-sm flex items-center justify-center z-50 p-4">
            <div className="bg-betway-dark border border-betway-gray rounded-xl w-full max-w-2xl shadow-2xl overflow-hidden">
                <div className="flex justify-between items-center p-4 border-b border-betway-gray bg-betway-gray/20">
                    <h3 className="text-xl font-bold text-white flex items-center gap-2">
                        <User className="w-5 h-5 text-betway-green" />
                        User Investigation
                    </h3>
                    <button onClick={onClose} className="text-betway-muted hover:text-white">
                        <X className="w-6 h-6" />
                    </button>
                </div>

                {loading ? (
                    <div className="p-8 text-center text-betway-muted">Loading user data...</div>
                ) : user ? (
                    <div className="p-6 space-y-6">
                        <div className="grid grid-cols-2 gap-4">
                            <div className="bg-betway-gray/30 p-4 rounded-lg">
                                <div className="text-betway-muted text-sm">User ID</div>
                                <div className="font-mono text-sm text-white break-all">{user.user_id}</div>
                            </div>
                            <div className="bg-betway-gray/30 p-4 rounded-lg">
                                <div className="text-betway-muted text-sm">Fraud Probability</div>
                                <div className="text-2xl font-bold text-red-500">
                                    {(user.fraud_probability * 100).toFixed(1)}%
                                </div>
                            </div>
                        </div>

                        <div className="grid grid-cols-3 gap-4">
                            <div className="bg-betway-gray/30 p-3 rounded border border-betway-gray/50">
                                <div className="flex items-center gap-2 text-betway-muted text-xs mb-1">
                                    <DollarSign className="w-3 h-3" /> Total Deposit
                                </div>
                                <div className="text-lg font-semibold text-white">
                                    {user.initial_deposit?.toFixed(2)}
                                </div>
                            </div>
                            <div className="bg-betway-gray/30 p-3 rounded border border-betway-gray/50">
                                <div className="flex items-center gap-2 text-betway-muted text-xs mb-1">
                                    <TrendingUp className="w-3 h-3" /> Total Wagered
                                </div>
                                <div className="text-lg font-semibold text-white">
                                    {user.bet_total_amt?.toFixed(2)}
                                </div>
                            </div>
                            <div className="bg-betway-gray/30 p-3 rounded border border-betway-gray/50">
                                <div className="flex items-center gap-2 text-betway-muted text-xs mb-1">
                                    <DollarSign className="w-3 h-3" /> Withdrawal Req
                                </div>
                                <div className="text-lg font-semibold text-yellow-400">
                                    {user.total_withdrawn?.toFixed(2)}
                                </div>
                            </div>
                        </div>

                        <div className="space-y-4">
                            {reviewSteps && reviewSteps.map((step) => (
                                <div key={step.id} className={`border rounded-lg overflow-hidden ${step.status === 'warning' ? 'border-orange-500/50 bg-orange-500/5' : 'border-betway-gray bg-betway-gray/20'}`}>
                                    <div className="p-4 flex items-center justify-between">
                                        <div>
                                            <h4 className="text-sm font-bold text-white flex items-center gap-2">
                                                <span className="bg-betway-gray text-xs px-2 py-0.5 rounded text-betway-muted">Step {step.id}</span>
                                                {step.title}
                                            </h4>
                                            <p className="text-xs text-betway-muted mt-1">{step.subtitle}</p>
                                        </div>
                                        <div className="flex items-center gap-3">
                                            {step.status === 'warning' ? (
                                                <span className="text-orange-500 text-xs font-bold flex items-center gap-1">
                                                    <AlertTriangle className="w-4 h-4" /> Warning
                                                </span>
                                            ) : (
                                                <span className="text-betway-green text-xs font-bold flex items-center gap-1">
                                                    <CheckCircle className="w-4 h-4" /> Passed
                                                </span>
                                            )}
                                        </div>
                                    </div>

                                    <div className="px-4 pb-4">
                                        <div className="space-y-2 mb-4">
                                            {step.checks.map((check, idx) => (
                                                <div key={idx} className="flex justify-between text-sm border-b border-betway-gray/30 pb-1 last:border-0">
                                                    <span className="text-gray-400">{check.name}</span>
                                                    <span className={check.status === 'Passed' ? 'text-betway-green' : 'text-red-400'}>
                                                        {check.status}
                                                    </span>
                                                </div>
                                            ))}
                                        </div>

                                        <div className="flex gap-2">
                                            <button
                                                onClick={() => {
                                                    const newSteps = reviewSteps.map(s => s.id === step.id ? { ...s, humanDecision: 'accept' } : s);
                                                    setReviewSteps(newSteps);
                                                }}
                                                className={`flex-1 py-2 rounded text-xs font-bold flex items-center justify-center gap-2 transition-colors ${step.humanDecision === 'accept'
                                                    ? 'bg-betway-green text-black'
                                                    : 'bg-betway-gray/50 text-gray-400 hover:bg-betway-gray'
                                                    }`}
                                            >
                                                <Check className="w-3 h-3" /> Accept
                                            </button>
                                            <button
                                                onClick={() => {
                                                    const newSteps = reviewSteps.map(s => s.id === step.id ? { ...s, humanDecision: 'reject' } : s);
                                                    setReviewSteps(newSteps);
                                                }}
                                                className={`flex-1 py-2 rounded text-xs font-bold flex items-center justify-center gap-2 transition-colors ${step.humanDecision === 'reject'
                                                    ? 'bg-red-600 text-white'
                                                    : 'bg-betway-gray/50 text-gray-400 hover:bg-betway-gray'
                                                    }`}
                                            >
                                                <X className="w-3 h-3" /> Reject
                                            </button>
                                        </div>
                                    </div>
                                </div>
                            ))}
                        </div>

                        <div className="flex gap-4 pt-4 border-t border-betway-gray">
                            <button
                                onClick={() => handleAction('approved')}
                                className="flex-1 bg-betway-green hover:bg-green-700 text-white py-3 rounded-lg font-bold flex items-center justify-center gap-2 transition-colors"
                            >
                                <Check className="w-5 h-5" /> Approve Withdrawal
                            </button>
                            <button
                                onClick={() => handleAction('rejected')}
                                className="flex-1 bg-red-600 hover:bg-red-700 text-white py-3 rounded-lg font-bold flex items-center justify-center gap-2 transition-colors"
                            >
                                <Ban className="w-5 h-5" /> Reject & Ban
                            </button>
                        </div>
                    </div>
                ) : (
                    <div className="p-8 text-center text-red-500">Failed to load user data.</div>
                )}
            </div>
        </div>
    );
};

export default UserDetail;
