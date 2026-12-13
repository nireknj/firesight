import React, { useState, useEffect } from 'react';
import {
  Map,
  Flame,
  BarChart2,
  Truck,
  Activity,
  AlertTriangle,
  Volume2,
  VolumeX,
  Radio,
} from 'lucide-react';
import { sound } from '../utils/sound';

export const NAV_ITEMS = [
  { id: 'operations', label: 'Live Operations', icon: Map, meta: '100m AOI' },
  { id: 'simulation', label: 'Spread Simulator', icon: Flame, meta: '12-hr CA' },
  { id: 'explainability', label: 'SHAP Attribution', icon: BarChart2, meta: 'XGBoost' },
  { id: 'dispatch', label: 'Crew & Dispatch', icon: Truck, meta: '6 Sectors' },
  { id: 'telemetry', label: 'Model Telemetry', icon: Activity, meta: '87.1% AUC' },
];

export default function SidebarNav({
  activeTab,
  setActiveTab,
  soundEnabled,
  setSoundEnabled,
  activeAlertsCount,
  onTriggerAlertModal,
  apiStatus,
}) {
  const [timeStr, setTimeStr] = useState('');
  const [utcStr, setUtcStr] = useState('');

  useEffect(() => {
    const updateTime = () => {
      const now = new Date();
      setTimeStr(now.toLocaleTimeString('en-IN', { timeZone: 'Asia/Kolkata', hour12: false }));
      setUtcStr(now.toISOString().slice(11, 19));
    };
    updateTime();
    const interval = setInterval(updateTime, 1000);
    return () => clearInterval(interval);
  }, []);

  const toggleSound = () => {
    const nextState = !soundEnabled;
    setSoundEnabled(nextState);
    sound.enabled = nextState;
    if (nextState) sound.click();
  };

  return (
    <>
      {/* Desktop Left Navigation Rail */}
      <aside className="hidden lg:flex lg:flex-col lg:w-60 lg:shrink-0 bg-[#151C1F] border-r border-[#263238] h-screen sticky top-0 select-none">
        {/* Brand Header */}
        <div className="px-4 py-4 border-b border-[#263238] flex items-center gap-3">
          <div className="w-8 h-8 rounded-md bg-[#E85D26]/15 border border-[#E85D26]/35 flex items-center justify-center text-[#E85D26] shrink-0">
            <Flame className="w-4 h-4" />
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-1.5">
              <span className="text-sm font-bold tracking-tight text-[#F1F5F6]">FireSight</span>
              <span className="text-[11px] font-mono-telemetry text-[#687982]">v2.4</span>
            </div>
            <p className="text-[11px] text-[#9AAAB2] truncate">USDMA Uttarakhand</p>
          </div>
        </div>

        {/* Severity Alert Trigger */}
        <div className="px-3 pt-3 pb-1">
          <button
            onClick={() => {
              sound.alert();
              onTriggerAlertModal();
            }}
            className="w-full flex items-center justify-between px-3 py-2 rounded-md bg-[#E5484D]/10 hover:bg-[#E5484D]/18 border border-[#E5484D]/30 text-[#F1F5F6] text-xs font-medium transition-colors"
          >
            <span className="flex items-center gap-2 text-[#E5484D]">
              <AlertTriangle className="w-3.5 h-3.5 shrink-0" />
              <span>Active Advisories</span>
            </span>
            {activeAlertsCount > 0 && (
              <span className="px-1.5 py-0.5 rounded bg-[#E5484D] text-white font-mono-telemetry text-[10px] font-semibold leading-none">
                {activeAlertsCount}
              </span>
            )}
          </button>
        </div>

        {/* Navigation Links */}
        <nav className="flex-1 px-3 py-3 space-y-1 overflow-y-auto" aria-label="Primary">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => {
                  sound.select();
                  setActiveTab(item.id);
                }}
                aria-current={isActive ? 'page' : undefined}
                className={`w-full flex items-center justify-between px-3 py-2 rounded-md text-xs font-medium transition-colors ${
                  isActive
                    ? 'bg-[#1C2529] text-[#F1F5F6] border border-[#34444C]'
                    : 'text-[#9AAAB2] hover:text-[#F1F5F6] hover:bg-[#1C2529]/50 border border-transparent'
                }`}
              >
                <span className="flex items-center gap-2.5 min-w-0">
                  <Icon className={`w-4 h-4 shrink-0 ${isActive ? 'text-[#E85D26]' : 'text-[#687982]'}`} />
                  <span className="truncate">{item.label}</span>
                </span>
                <span className="text-[10px] font-mono-telemetry text-[#687982] shrink-0">
                  {item.meta}
                </span>
              </button>
            );
          })}
        </nav>

        {/* Operational Footer Telemetry */}
        <div className="p-3 border-t border-[#263238] space-y-2.5 text-xs">
          <div className="px-2.5 py-2 rounded-md bg-[#0E1315] border border-[#263238] space-y-1.5">
            <div className="flex items-center justify-between">
              <span className="text-[11px] text-[#9AAAB2] flex items-center gap-1.5">
                <Radio className="w-3 h-3 text-[#687982]" />
                <span>Engine</span>
              </span>
              <span
                className={`text-[10px] font-mono-telemetry font-medium flex items-center gap-1.5 ${
                  apiStatus === 'connected' ? 'text-[#2EB872]' : 'text-[#F5A623]'
                }`}
              >
                <span
                  className={`w-1.5 h-1.5 rounded-full ${
                    apiStatus === 'connected' ? 'bg-[#2EB872]' : 'bg-[#F5A623]'
                  }`}
                />
                {apiStatus === 'connected' ? 'API LIVE' : 'LOCAL CA'}
              </span>
            </div>

            <div className="flex items-center justify-between text-[11px] font-mono-telemetry">
              <span className="text-[#687982]">IST</span>
              <span className="text-[#F1F5F6]">{timeStr}</span>
            </div>
            <div className="flex items-center justify-between text-[11px] font-mono-telemetry">
              <span className="text-[#687982]">UTC</span>
              <span className="text-[#9AAAB2]">{utcStr}</span>
            </div>
          </div>

          <div className="flex items-center justify-between px-1">
            <span className="text-[11px] text-[#687982]">Audio Telemetry</span>
            <button
              onClick={toggleSound}
              title={soundEnabled ? 'Mute Audio FX' : 'Enable Audio FX'}
              aria-label={soundEnabled ? 'Mute Audio FX' : 'Enable Audio FX'}
              className="p-1.5 rounded-md border border-[#263238] bg-[#0E1315] text-[#9AAAB2] hover:text-[#F1F5F6] hover:border-[#34444C] transition-colors"
            >
              {soundEnabled ? <Volume2 className="w-3.5 h-3.5" /> : <VolumeX className="w-3.5 h-3.5 text-[#687982]" />}
            </button>
          </div>
        </div>
      </aside>

      {/* Mobile / Tablet Compact Header + Tab Bar */}
      <header className="lg:hidden w-full bg-[#151C1F] border-b border-[#263238] sticky top-0 z-50">
        <div className="px-4 py-2.5 flex items-center justify-between gap-3 border-b border-[#263238]">
          <div className="flex items-center gap-2.5">
            <div className="w-7 h-7 rounded-md bg-[#E85D26]/15 border border-[#E85D26]/35 flex items-center justify-center text-[#E85D26]">
              <Flame className="w-4 h-4" />
            </div>
            <div>
              <div className="flex items-center gap-1.5">
                <span className="text-sm font-bold text-[#F1F5F6]">FireSight</span>
                <span className="text-[10px] font-mono-telemetry text-[#687982]">USDMA</span>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <span className="text-[11px] font-mono-telemetry text-[#9AAAB2] hidden sm:inline">
              {timeStr} IST
            </span>
            <button
              onClick={() => {
                sound.alert();
                onTriggerAlertModal();
              }}
              className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-md bg-[#E5484D]/12 border border-[#E5484D]/35 text-[#E5484D] text-xs font-medium"
            >
              <AlertTriangle className="w-3.5 h-3.5" />
              <span>{activeAlertsCount}</span>
            </button>
            <button
              onClick={toggleSound}
              aria-label={soundEnabled ? 'Mute Audio FX' : 'Enable Audio FX'}
              className="p-1.5 rounded-md border border-[#263238] bg-[#0E1315] text-[#9AAAB2]"
            >
              {soundEnabled ? <Volume2 className="w-4 h-4" /> : <VolumeX className="w-4 h-4 text-[#687982]" />}
            </button>
          </div>
        </div>

        <nav className="px-3 py-1.5 flex items-center gap-1 overflow-x-auto" aria-label="Primary Mobile">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => {
                  sound.select();
                  setActiveTab(item.id);
                }}
                className={`flex items-center gap-1.5 px-2.5 py-1.5 rounded-md text-xs font-medium whitespace-nowrap transition-colors ${
                  isActive
                    ? 'bg-[#1C2529] text-[#F1F5F6] border border-[#34444C]'
                    : 'text-[#9AAAB2] hover:text-[#F1F5F6] border border-transparent'
                }`}
              >
                <Icon className={`w-3.5 h-3.5 ${isActive ? 'text-[#E85D26]' : 'text-[#687982]'}`} />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>
      </header>
    </>
  );
}
