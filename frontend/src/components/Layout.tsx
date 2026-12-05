import React from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import {
  Activity,
  BarChart3,
  Brain,
  Briefcase,
  Eye,
  FileSpreadsheet,
  LayoutDashboard,
  LogOut,
  Settings,
  ShieldAlert,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const navItems = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/portfolios', label: 'Portfolios', icon: Briefcase },
  { to: '/watchlists', label: 'Watchlists', icon: Eye },
  { to: '/market', label: 'Market & Charts', icon: BarChart3 },
  { to: '/fundamentals', label: 'Fundamentals', icon: FileSpreadsheet },
  { to: '/risk', label: 'Risk Analytics', icon: ShieldAlert },
  { to: '/backtest', label: 'Backtesting', icon: Activity },
  { to: '/ml', label: 'ML Research', icon: Brain },
  { to: '/settings', label: 'Settings & Providers', icon: Settings },
];

export function Layout() {
  const { user, logout } = useAuth();

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          Quant<span>Forge</span>
        </div>
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === '/'}
              className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}
            >
              <Icon size={17} />
              <span>{item.label}</span>
            </NavLink>
          );
        })}
      </aside>

      <div className="main-area">
        <header className="topbar">
          <div className="muted" style={{ fontSize: '0.88rem' }}>
            Quantitative Research &amp; Portfolio Analytics (Research-Only Scope)
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <span style={{ fontSize: '0.88rem' }}>{user?.username}</span>
            <button type="button" className="btn btn-secondary" onClick={logout}>
              <LogOut size={15} /> Logout
            </button>
          </div>
        </header>
        <main className="content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
