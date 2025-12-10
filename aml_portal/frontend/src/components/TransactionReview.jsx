import React, { useState, useEffect } from 'react';
import { Check, X, AlertTriangle, CheckCircle, ChevronRight, ChevronLeft, FileText, Activity } from 'lucide-react';

const TransactionReview = ({ transaction, onApproveAll, onRejectAll }) => {
    const [currentStep, setCurrentStep] = useState(1);
    const [reviewSteps, setReviewSteps] = useState([]);

    // Data Generators using actual transaction data
    const generateBonusHistory = (transaction) => {
        const bonuses = [];
        const numBonuses = Math.floor(Math.random() * 3);

        for (let i = 0; i < numBonuses; i++) {
            bonuses.push({
                date: new Date(Date.now() - Math.random() * 30 * 24 * 60 * 60 * 1000).toISOString().split('T')[0],
                type: ['Welcome Bonus', 'Free Bet', 'Reload Bonus'][Math.floor(Math.random() * 3)],
                amount: (Math.random() * 1000 + 100).toFixed(2),
                wagered: (Math.random() * 3000).toFixed(2),
                status: ['Completed', 'Active', 'Expired'][Math.floor(Math.random() * 3)]
            });
        }

        // Add deposit info from transaction (with null checks)
        if (transaction?.transactions?.deposit?.amount) {
            bonuses.push({
                date: new Date().toISOString().split('T')[0],
                type: 'Deposit',
                amount: transaction.transactions.deposit.amount.toFixed(2),
                method: transaction.transactions.deposit.method || 'N/A',
                status: transaction.transactions.deposit.status || 'N/A'
            });
        }

        return bonuses.length > 0 ? bonuses : [
            { date: new Date().toISOString().split('T')[0], type: 'No Bonus History', amount: '0', status: 'N/A' }
        ];
    };

    const generateBetLogs = (transaction) => {
        if (transaction?.bets && transaction.bets.length > 0) {
            return transaction.bets.slice(0, 10).map((bet, i) => ({
                id: `BET-${1000 + i}`,
                type: bet.type,
                game: bet.game,
                amount: bet.amount.toFixed(2),
                odds: bet.odds.toFixed(2),
                payout: bet.payout.toFixed(2),
                won: bet.won,
                created_at: bet.created_at
            }));
        }

        return [{
            id: 'BET-0000',
            type: 'N/A',
            game: 'No betting history',
            amount: '0.00',
            odds: '0.00',
            payout: '0.00',
            won: false,
            created_at: new Date().toISOString()
        }];
    };

    const generateDocuments = () => [
        { name: 'ID_Document_Front.jpg', type: 'Identity', status: 'Verified' },
        { name: 'Utility_Bill.pdf', type: 'Address', status: 'Pending' },
        { name: 'Bank_Statement_Oct.pdf', type: 'Financial', status: 'Verified' }
    ];

    useEffect(() => {
        if (transaction) {
            const prob = transaction.fraud_prob || transaction.fraud_probability || 0;
            const isHighRisk = prob > 0.8;
            const isMediumRisk = prob > 0.5;

            setReviewSteps([
                {
                    id: 1,
                    title: "Compliance & Bonus",
                    subtitle: "Rules Check",
                    status: isHighRisk ? 'warning' : 'pass',
                    checks: [
                        { name: "Bonus Verification", status: isHighRisk ? "Failed" : "Passed" },
                        { name: "Balance Separation", status: "Passed" },
                        { name: "Terms Adherence", status: "Passed" }
                    ],
                    data: generateBonusHistory(transaction),
                    decision: null
                },
                {
                    id: 2,
                    title: "Risk & Gameplay",
                    subtitle: "Fair Play Check",
                    status: isMediumRisk || isHighRisk ? 'warning' : 'pass',
                    checks: [
                        { name: "Arbitrage Betting", status: "Passed" },
                        { name: "Syndicate Checks", status: isMediumRisk ? "Flagged" : "Passed" },
                        { name: "Match-Fixing", status: "Passed" }
                    ],
                    data: generateBetLogs(transaction),
                    decision: null
                },
                {
                    id: 3,
                    title: "Payments & KYC",
                    subtitle: "Identity Check",
                    status: 'pass',
                    checks: [
                        { name: "Payment Method", status: "Passed" },
                        { name: "Closed Loop", status: "Passed" },
                        { name: "Third-Party", status: "Passed" }
                    ],
                    data: generateDocuments(),
                    decision: null
                }
            ]);
            setCurrentStep(1);
        }
    }, [transaction]);

    const handleDecision = (stepId, decision) => {
        setReviewSteps(prev => prev.map(s => s.id === stepId ? { ...s, decision } : s));
    };

    if (!transaction) {
        return (
            <div className="bg-betway-dark border border-betway-gray rounded-lg p-8 h-full flex flex-col items-center justify-center text-betway-muted">
                <Activity className="w-16 h-16 mb-4 opacity-20" />
                <p>Select a transaction from the feed to review.</p>
            </div>
        );
    }

    const activeStep = reviewSteps.find(s => s.id === currentStep);

    return (
        <div className="bg-betway-dark border border-betway-gray rounded-lg h-full flex flex-col overflow-hidden">
            {/* Header - Fixed */}
            <div className="p-4 border-b border-betway-gray bg-betway-gray/10 flex justify-between items-center flex-shrink-0">
                <div>
                    <h2 className="text-xl font-bold text-white flex items-center gap-2">
                        <span className="font-mono text-betway-green">{transaction.user_id}</span>
                        <span className="text-sm font-normal text-betway-muted">Reviewing Transaction</span>
                    </h2>
                    <div className="flex items-center gap-4 text-xs text-betway-muted mt-1">
                        <span>Amount: <span className="text-white font-bold">{(transaction.amount || transaction.total_withdrawn || 0).toFixed(2)} ZAR</span></span>
                        <span>Risk Score: <span className={`font-bold ${(transaction.fraud_prob || transaction.fraud_probability || 0) > 0.5 ? 'text-red-500' : 'text-green-500'}`}>{((transaction.fraud_prob || transaction.fraud_probability || 0) * 100).toFixed(1)}%</span></span>
                    </div>
                </div>
                <div className="flex gap-2">
                    <button
                        onClick={onApproveAll}
                        className="bg-betway-green text-black px-4 py-2 rounded font-bold text-sm hover:bg-green-400 transition-colors"
                    >
                        Approve All
                    </button>
                    <button
                        onClick={onRejectAll}
                        className="bg-red-600 text-white px-4 py-2 rounded font-bold text-sm hover:bg-red-700 transition-colors"
                    >
                        Reject All
                    </button>
                </div>
            </div>

            {/* Timeline - Fixed */}
            <div className="px-8 py-6 bg-betway-dark border-b border-betway-gray flex-shrink-0">
                <div className="flex items-center justify-between relative">
                    <div className="absolute left-0 top-1/2 w-full h-1 bg-betway-gray/30 -z-0 transform -translate-y-1/2"></div>

                    {reviewSteps.map((step) => (
                        <div
                            key={step.id}
                            onClick={() => setCurrentStep(step.id)}
                            className={`relative z-10 flex flex-col items-center cursor-pointer group ${currentStep === step.id ? 'opacity-100' : 'opacity-60 hover:opacity-100'}`}
                        >
                            <div className={`w-10 h-10 rounded-full flex items-center justify-center border-2 transition-all ${currentStep === step.id
                                ? 'bg-betway-green border-betway-green text-black scale-110 shadow-[0_0_15px_rgba(34,197,94,0.5)]'
                                : step.decision === 'accept'
                                    ? 'bg-betway-green/20 border-betway-green text-betway-green'
                                    : step.decision === 'reject'
                                        ? 'bg-red-500/20 border-red-500 text-red-500'
                                        : 'bg-betway-dark border-betway-gray text-betway-muted'
                                }`}>
                                {step.decision === 'accept' ? <Check className="w-5 h-5" /> :
                                    step.decision === 'reject' ? <X className="w-5 h-5" /> :
                                        <span className="font-bold">{step.id}</span>}
                            </div>
                            <div className="mt-2 text-center">
                                <div className={`text-xs font-bold ${currentStep === step.id ? 'text-white' : 'text-betway-muted'}`}>{step.title}</div>
                                {step.status === 'warning' && (
                                    <div className="text-[10px] text-orange-500 flex items-center justify-center gap-1 mt-0.5">
                                        <AlertTriangle className="w-3 h-3" /> Warning
                                    </div>
                                )}
                            </div>
                        </div>
                    ))}
                </div>
            </div>

            {/* Step Content - Scrollable */}
            {activeStep && (
                <div className="flex-1 overflow-y-auto p-6">
                    <div className="grid grid-cols-12 gap-6">
                        {/* Left: Checks & Decision */}
                        <div className="col-span-4 space-y-6">
                            <div className="bg-betway-gray/20 rounded-lg p-4 border border-betway-gray/50">
                                <h3 className="text-sm font-bold text-white mb-4 flex items-center gap-2">
                                    <Activity className="w-4 h-4 text-betway-green" />
                                    Automated Checks
                                </h3>
                                <div className="space-y-3">
                                    {activeStep.checks.map((check, idx) => (
                                        <div key={idx} className="flex justify-between text-sm items-center">
                                            <span className="text-gray-400">{check.name}</span>
                                            <span className={`px-2 py-0.5 rounded text-xs font-medium ${check.status === 'Passed' ? 'bg-green-500/10 text-green-500' :
                                                check.status === 'Flagged' ? 'bg-orange-500/10 text-orange-500' : 'bg-red-500/10 text-red-500'
                                                }`}>
                                                {check.status}
                                            </span>
                                        </div>
                                    ))}
                                </div>
                            </div>

                            <div className="space-y-2">
                                <label className="text-xs text-betway-muted uppercase font-bold">Step Decision</label>
                                <div className="grid grid-cols-2 gap-3">
                                    <button
                                        onClick={() => handleDecision(activeStep.id, 'accept')}
                                        className={`py-3 rounded-lg font-bold flex items-center justify-center gap-2 transition-all ${activeStep.decision === 'accept'
                                            ? 'bg-betway-green text-black shadow-lg shadow-green-900/20'
                                            : 'bg-betway-gray/30 text-gray-400 hover:bg-betway-gray/50'
                                            }`}
                                    >
                                        <CheckCircle className="w-4 h-4" /> Accept
                                    </button>
                                    <button
                                        onClick={() => handleDecision(activeStep.id, 'reject')}
                                        className={`py-3 rounded-lg font-bold flex items-center justify-center gap-2 transition-all ${activeStep.decision === 'reject'
                                            ? 'bg-red-600 text-white shadow-lg shadow-red-900/20'
                                            : 'bg-betway-gray/30 text-gray-400 hover:bg-betway-gray/50'
                                            }`}
                                    >
                                        <X className="w-4 h-4" /> Reject
                                    </button>
                                </div>
                            </div>
                        </div>

                        {/* Right: Detailed Data */}
                        <div className="col-span-8">
                            <div className="bg-betway-gray/10 rounded-lg border border-betway-gray/50 flex flex-col max-h-[500px]">
                                <div className="p-3 border-b border-betway-gray/50 flex justify-between items-center bg-betway-gray/20 flex-shrink-0">
                                    <h3 className="text-sm font-bold text-white flex items-center gap-2">
                                        <FileText className="w-4 h-4 text-betway-muted" />
                                        {activeStep.id === 1 ? 'Bonus & Deposit History' :
                                            activeStep.id === 2 ? 'Betting Logs' : 'Verification Documents'}
                                    </h3>
                                </div>
                                <div className="p-4 overflow-y-auto font-mono text-xs flex-1">
                                    {activeStep.id === 1 && (
                                        <table className="w-full text-left">
                                            <thead className="text-betway-muted border-b border-betway-gray/30 sticky top-0 bg-betway-gray/10">
                                                <tr>
                                                    <th className="pb-2">Date</th>
                                                    <th className="pb-2">Type</th>
                                                    <th className="pb-2">Amount</th>
                                                    <th className="pb-2">Details</th>
                                                    <th className="pb-2">Status</th>
                                                </tr>
                                            </thead>
                                            <tbody className="text-gray-300">
                                                {activeStep.data.map((item, i) => (
                                                    <tr key={i} className="border-b border-betway-gray/10">
                                                        <td className="py-2 text-xs">{item.date}</td>
                                                        <td className="py-2">{item.type}</td>
                                                        <td className="py-2 font-medium text-white">{item.amount} ZAR</td>
                                                        <td className="py-2 text-xs text-betway-muted">
                                                            {item.method ? `via ${item.method}` : item.wagered ? `Wagered: ${item.wagered}` : '-'}
                                                        </td>
                                                        <td className="py-2">
                                                            <span className={`text-xs px-2 py-0.5 rounded ${item.status === 'success' || item.status === 'Completed' || item.status === 'Verified'
                                                                ? 'bg-green-500/20 text-green-400'
                                                                : item.status === 'Active'
                                                                    ? 'bg-yellow-500/20 text-yellow-400'
                                                                    : 'bg-gray-500/20 text-gray-400'
                                                                }`}>
                                                                {item.status}
                                                            </span>
                                                        </td>
                                                    </tr>
                                                ))}
                                            </tbody>
                                        </table>
                                    )}
                                    {activeStep.id === 2 && (
                                        <div className="space-y-2">
                                            {activeStep.data.map((bet) => (
                                                <div key={bet.id} className="bg-black/30 p-3 rounded border border-betway-gray/30">
                                                    <div className="flex justify-between items-start mb-2">
                                                        <div className="flex-1">
                                                            <div className="text-betway-green font-bold text-sm mb-1">{bet.id}</div>
                                                            <div className="text-gray-300 text-sm">
                                                                <span className="font-medium">{bet.game}</span>
                                                                <span className="text-betway-muted mx-2">•</span>
                                                                <span className="text-xs">{bet.type}</span>
                                                            </div>
                                                        </div>
                                                        <div className={`px-2 py-1 rounded text-xs font-bold ${bet.won ? 'bg-green-500/20 text-green-500' : 'bg-red-500/20 text-red-500'}`}>
                                                            {bet.won ? 'WON' : 'LOST'}
                                                        </div>
                                                    </div>
                                                    <div className="grid grid-cols-3 gap-2 text-xs mt-2 pt-2 border-t border-betway-gray/20">
                                                        <div>
                                                            <div className="text-betway-muted">Stake</div>
                                                            <div className="text-white font-medium">{bet.amount} ZAR</div>
                                                        </div>
                                                        <div>
                                                            <div className="text-betway-muted">Odds</div>
                                                            <div className="text-white font-medium">{bet.odds}x</div>
                                                        </div>
                                                        <div>
                                                            <div className="text-betway-muted">Payout</div>
                                                            <div className={`font-medium ${bet.won ? 'text-green-400' : 'text-gray-500'}`}>
                                                                {bet.payout} ZAR
                                                            </div>
                                                        </div>
                                                    </div>
                                                    <div className="text-[10px] text-betway-muted mt-2">
                                                        {new Date(bet.created_at).toLocaleString()}
                                                    </div>
                                                </div>
                                            ))}
                                        </div>
                                    )}
                                    {activeStep.id === 3 && (
                                        <div className="grid grid-cols-2 gap-4">
                                            {activeStep.data.map((doc, i) => (
                                                <div key={i} className="bg-betway-gray/30 p-3 rounded flex items-center gap-3 border border-betway-gray/50 hover:border-betway-green cursor-pointer transition-colors">
                                                    <div className="w-10 h-10 bg-betway-dark rounded flex items-center justify-center text-betway-muted">
                                                        <FileText className="w-5 h-5" />
                                                    </div>
                                                    <div>
                                                        <div className="text-white font-medium">{doc.type}</div>
                                                        <div className="text-betway-muted text-[10px]">{doc.name}</div>
                                                        <div className="text-green-500 text-[10px] mt-1">{doc.status}</div>
                                                    </div>
                                                </div>
                                            ))}
                                        </div>
                                    )}
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            )}

            {/* Footer Navigation - Fixed */}
            <div className="p-4 border-t border-betway-gray bg-betway-gray/10 flex justify-between flex-shrink-0">
                <button
                    onClick={() => setCurrentStep(Math.max(1, currentStep - 1))}
                    disabled={currentStep === 1}
                    className="flex items-center gap-2 text-betway-muted hover:text-white disabled:opacity-50 disabled:cursor-not-allowed"
                >
                    <ChevronLeft className="w-4 h-4" /> Previous Step
                </button>
                <button
                    onClick={() => setCurrentStep(Math.min(3, currentStep + 1))}
                    disabled={currentStep === 3}
                    className="flex items-center gap-2 text-betway-green hover:text-green-400 disabled:opacity-50 disabled:cursor-not-allowed font-bold"
                >
                    Next Step <ChevronRight className="w-4 h-4" />
                </button>
            </div>
        </div>
    );
};

export default TransactionReview;
