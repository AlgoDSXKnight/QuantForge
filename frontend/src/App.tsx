import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { Layout } from './components/Layout';
import { AuthProvider, useAuth } from './context/AuthContext';
import { BacktestPage } from './pages/BacktestPage';
import { DashboardPage } from './pages/DashboardPage';
import { FundamentalsPage } from './pages/FundamentalsPage';
import { LoginPage } from './pages/LoginPage';
import { MarketPage } from './pages/MarketPage';
import { MLPage } from './pages/MLPage';
import { PortfoliosPage } from './pages/PortfoliosPage';
import { RiskPage } from './pages/RiskPage';
import { SettingsPage } from './pages/SettingsPage';
import { WatchlistsPage } from './pages/WatchlistsPage';

function AppRoutes() {
  const { user, loading } = useAuth();

  if (loading) {
    return <div className="auth-container">Loading QuantForge...</div>;
  }

  if (!user) {
    return <LoginPage />;
  }

  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<DashboardPage />} />
        <Route path="/portfolios" element={<PortfoliosPage />} />
        <Route path="/watchlists" element={<WatchlistsPage />} />
        <Route path="/market" element={<MarketPage />} />
        <Route path="/fundamentals" element={<FundamentalsPage />} />
        <Route path="/risk" element={<RiskPage />} />
        <Route path="/backtest" element={<BacktestPage />} />
        <Route path="/ml" element={<MLPage />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}

export function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
