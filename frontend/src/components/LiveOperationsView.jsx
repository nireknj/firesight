import React from 'react';
import {
  Flame,
  ShieldAlert,
  Wind,
  Thermometer,
  Droplets,
  ArrowUpRight,
  Play,
  Pause,
  RotateCcw,
} from 'lucide-react';
import MapView from './MapView';
import { DISTRICT_HOTSPOTS, MODEL_PERFORMANCE_METRICS } from '../utils/constants';
import { sound } from '../utils/sound';

export default function LiveOperationsView({
  simulationFrame,
  currentHour,
  setCurrentHour,
  maxHour,
  simRunning,
  setSimRunning,
  burnedData,
  ignitionPoint,
  setIgnitionPoint,
  clickToIgniteMode,
  setClickToIgniteMode,
  selectedDistrict,
  setSelectedDistrict,
  onIgnitionTrigger,
  weatherParams,
  onNavigateTab,
}) {
  const currentStats = burnedData[currentHour] || {
    hour: currentHour,
    burned_km2: currentHour === 0 ? 0.08 : +(Math.pow(currentHour + 1, 2.1) * 0.08).toFixed(2),
    burned_cells: currentHour === 0 ? 8 : Math.round(Math.pow(currentHour + 1, 2.1) * 8),
  };

  const activeSector =
    DISTRICT_HOTSPOTS.find((d) => d.id === selectedDistrict) || DISTRICT_HOTSPOTS[0];

  const isCrownRisk = weatherParams.temperature > 35 || (currentHour >= 5 && currentStats.burned_km2 > 8);

  return (
    <div className="flex-1 flex flex-col min-h-0">
      {/* Top Operational Telemetry Strip (hairline-divided, not 4 generic boxes) */}
      <div className="bg-[#151C1F] border-b border-[#263238] px-4 lg:px-6 py-3 flex flex-wrap items-center justify-between gap-4">
        <div className="flex flex-wrap items-center divide-x divide-[#263238] text-xs">
          <div className="pr-4">
            <div className="text-[11px] text-[#687982]">Uttarakhand AOI</div>
            <div className="font-mono-telemetry font-semibold text-[#F1F5F6] mt-0.5">
              8,624,700 cells <span className="text-[#687982] font-normal">(100m)</span>
            </div>
          </div>

          <div className="px-4">
            <div className="text-[11px] text-[#687982]">XGBoost Validation</div>
            <div className="font-mono-telemetry font-semibold text-[#2EB872] mt-0.5">
              {(MODEL_PERFORMANCE_METRICS.auc * 100).toFixed(2)}% AUC
            </div>
          </div>

          <div className="px-4">
            <div className="text-[11px] text-[#687982]">Projected Burn (T+{currentHour}h)</div>
            <div className="font-mono-telemetry font-semibold text-[#F1F5F6] mt-0.5">
              {currentStats.burned_km2} km²
            </div>
          </div>

          <div className="pl-4 hidden sm:block">
            <div className="text-[11px] text-[#687982]">Critical Sectors</div>
            <div className="font-mono-telemetry font-semibold text-[#E5484D] mt-0.5">
              3 Active (Pauri, Corbett, Almora)
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => {
              sound.ignite();
              setClickToIgniteMode(!clickToIgniteMode);
            }}
            className={`px-3 py-1.5 rounded-md text-xs font-medium flex items-center gap-1.5 transition-colors ${
              clickToIgniteMode
                ? 'bg-[#E5484D] text-white'
                : 'bg-[#E85D26] hover:bg-[#F26D38] text-white'
            }`}
          >
            <Flame className="w-3.5 h-3.5" />
            <span>{clickToIgniteMode ? 'Click Map to Ignite' : 'Ignite Sector'}</span>
          </button>

          <button
            onClick={() => {
              sound.click();
              onNavigateTab('dispatch');
            }}
            className="px-3 py-1.5 rounded-md bg-[#1C2529] hover:bg-[#222D32] border border-[#34444C] text-[#F1F5F6] text-xs font-medium flex items-center gap-1.5 transition-colors"
          >
            <ShieldAlert className="w-3.5 h-3.5 text-[#9AAAB2]" />
            <span>Dispatch Matrix</span>
          </button>
        </div>
      </div>

      {/* Main Split Spatial Workspace */}
      <div className="flex-1 p-4 lg:p-5 grid grid-cols-1 xl:grid-cols-12 gap-4 min-h-0">
        {/* Left: 100m Geo-Spatial Map (8 cols on xl) */}
        <div className="xl:col-span-8 flex flex-col gap-3 min-h-0">
          <MapView
            simulationFrame={simulationFrame}
            currentHour={currentHour}
            ignitionPoint={ignitionPoint}
            setIgnitionPoint={setIgnitionPoint}
            clickToIgniteMode={clickToIgniteMode}
            setClickToIgniteMode={setClickToIgniteMode}
            selectedDistrict={selectedDistrict}
            setSelectedDistrict={setSelectedDistrict}
            onIgnitionTrigger={onIgnitionTrigger}
            heightClass="h-[440px] lg:h-[560px] xl:h-[calc(100vh-215px)]"
          />

          {/* Compact Inline Spread Playback Bar */}
          <div className="bg-[#151C1F] border border-[#263238] rounded-lg px-4 py-2.5 flex flex-wrap items-center gap-4">
            <div className="flex items-center gap-1.5">
              <button
                onClick={() => {
                  sound.select();
                  if (currentHour >= maxHour) setCurrentHour(0);
                  setSimRunning(!simRunning);
                }}
                className="px-2.5 py-1.5 rounded-md bg-[#E85D26] hover:bg-[#F26D38] text-white text-xs font-medium flex items-center gap-1.5 transition-colors"
              >
                {simRunning ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5 fill-current" />}
                <span>{simRunning ? 'Pause' : 'Play'}</span>
              </button>
              <button
                onClick={() => {
                  sound.click();
                  setSimRunning(false);
                  setCurrentHour(0);
                }}
                title="Reset to T+0h"
                aria-label="Reset timeline"
                className="p-1.5 rounded-md bg-[#1C2529] hover:bg-[#222D32] border border-[#263238] text-[#9AAAB2] hover:text-[#F1F5F6] transition-colors"
              >
                <RotateCcw className="w-3.5 h-3.5" />
              </button>
            </div>

            <div className="flex-1 min-w-[180px] flex items-center gap-3">
              <span className="text-xs font-mono-telemetry text-[#9AAAB2] shrink-0">
                T+{String(currentHour).padStart(2, '0')}:00
              </span>
              <input
                type="range"
                min="0"
                max={maxHour}
                value={currentHour}
                onChange={(e) => {
                  const val = parseInt(e.target.value, 10);
                  setCurrentHour(val);
                  sound.playBeep(500 + val * 60, 'sine', 0.03, 0.05);
                }}
                aria-label="Simulation hour"
                className="fs-range"
              />
              <span className="text-xs font-mono-telemetry text-[#687982] shrink-0">
                {maxHour}h
              </span>
            </div>

            <button
              onClick={() => {
                sound.click();
                onNavigateTab('simulation');
              }}
              className="text-xs text-[#9AAAB2] hover:text-[#F1F5F6] font-medium flex items-center gap-1 transition-colors"
            >
              <span>Full Simulator</span>
              <ArrowUpRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        {/* Right: Sector Threat Leaderboard & Active Sector Telemetry (4 cols on xl) */}
        <div className="xl:col-span-4 flex flex-col gap-4 min-h-0">
          {/* Active Sector Summary */}
          <div className="bg-[#151C1F] border border-[#263238] rounded-lg p-4 space-y-3">
            <div className="flex items-start justify-between gap-2">
              <div>
                <h2 className="text-sm font-semibold text-[#F1F5F6]">{activeSector.name}</h2>
                <p className="text-xs text-[#9AAAB2] mt-0.5">{activeSector.fuelType}</p>
              </div>
              <span
                className={`px-2 py-0.5 rounded-full text-[11px] font-mono-telemetry font-medium shrink-0 ${
                  activeSector.riskLevel === 'CRITICAL'
                    ? 'bg-[#E5484D]/15 text-[#E5484D] border border-[#E5484D]/30'
                    : activeSector.riskLevel === 'ELEVATED'
                    ? 'bg-[#F5A623]/15 text-[#F5A623] border border-[#F5A623]/30'
                    : 'bg-[#2EB872]/15 text-[#2EB872] border border-[#2EB872]/30'
                }`}
              >
                {(activeSector.riskScore * 100).toFixed(0)}% RISK
              </span>
            </div>

            <div className="grid grid-cols-3 gap-2 pt-2 border-t border-[#263238] text-xs font-mono-telemetry">
              <div>
                <div className="text-[10px] text-[#687982] font-sans">Slope / Elev</div>
                <div className="text-[#F1F5F6] font-medium mt-0.5">
                  {activeSector.slope} · {activeSector.elevationM}m
                </div>
              </div>
              <div>
                <div className="text-[10px] text-[#687982] font-sans">Surface Temp</div>
                <div className="text-[#F1F5F6] font-medium mt-0.5">{activeSector.temp}</div>
              </div>
              <div>
                <div className="text-[10px] text-[#687982] font-sans">Crew Needed</div>
                <div className="text-[#F1F5F6] font-medium mt-0.5">
                  {activeSector.recommendedPersonnel} QRT
                </div>
              </div>
            </div>
          </div>

          {/* Regional Sector Leaderboard */}
          <div className="bg-[#151C1F] border border-[#263238] rounded-lg flex flex-col flex-1 min-h-0">
            <div className="px-4 py-3 border-b border-[#263238] flex items-center justify-between">
              <h3 className="text-xs font-semibold text-[#F1F5F6]">Monitored Sectors</h3>
              <span className="text-[11px] font-mono-telemetry text-[#687982]">
                {DISTRICT_HOTSPOTS.length} ZONES
              </span>
            </div>

            <div className="divide-y divide-[#263238] overflow-y-auto">
              {DISTRICT_HOTSPOTS.map((district) => {
                const isSelected = district.id === selectedDistrict;
                const isCritical = district.riskLevel === 'CRITICAL';
                const isElevated = district.riskLevel === 'ELEVATED';

                return (
                  <button
                    key={district.id}
                    onClick={() => {
                      sound.select();
                      setSelectedDistrict(district.id);
                    }}
                    className={`w-full text-left px-4 py-2.5 flex items-center justify-between gap-3 transition-colors ${
                      isSelected ? 'bg-[#1C2529]' : 'hover:bg-[#1C2529]/50'
                    }`}
                  >
                    <div className="flex items-center gap-2.5 min-w-0">
                      <span
                        className={`w-2 h-2 rounded-full shrink-0 ${
                          isCritical
                            ? 'bg-[#E5484D]'
                            : isElevated
                            ? 'bg-[#F5A623]'
                            : 'bg-[#2EB872]'
                        }`}
                      />
                      <div className="min-w-0">
                        <div className="text-xs font-medium text-[#F1F5F6] truncate">
                          {district.name}
                        </div>
                        <div className="text-[11px] text-[#687982] truncate">
                          {district.slope} slope · {district.temp} · {district.humidity} RH
                        </div>
                      </div>
                    </div>

                    <div className="text-right shrink-0 font-mono-telemetry">
                      <div className="text-xs font-semibold text-[#F1F5F6]">
                        {(district.riskScore * 100).toFixed(0)}%
                      </div>
                      <div
                        className={`text-[10px] ${
                          isCritical
                            ? 'text-[#E5484D]'
                            : isElevated
                            ? 'text-[#F5A623]'
                            : 'text-[#2EB872]'
                        }`}
                      >
                        {district.riskLevel}
                      </div>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>

          {/* Atmospheric Snapshot Bar */}
          <div className="bg-[#151C1F] border border-[#263238] rounded-lg px-4 py-3 flex items-center justify-between gap-3 text-xs">
            <div className="flex items-center gap-4 font-mono-telemetry text-[#9AAAB2]">
              <span className="flex items-center gap-1.5" title="Wind Speed">
                <Wind className="w-3.5 h-3.5 text-[#38BDF8]" />
                <span className="text-[#F1F5F6]">{weatherParams.windSpeed}</span> m/s
              </span>
              <span className="flex items-center gap-1.5" title="Ambient Temperature">
                <Thermometer className="w-3.5 h-3.5 text-[#E85D26]" />
                <span className="text-[#F1F5F6]">{weatherParams.temperature}°C</span>
              </span>
              <span className="flex items-center gap-1.5" title="Relative Humidity">
                <Droplets className="w-3.5 h-3.5 text-[#38BDF8]" />
                <span className="text-[#F1F5F6]">{weatherParams.humidity}%</span>
              </span>
            </div>

            <span
              className={`text-[11px] font-mono-telemetry font-medium ${
                isCrownRisk ? 'text-[#E5484D]' : 'text-[#2EB872]'
              }`}
            >
              {isCrownRisk ? 'CROWN RISK' : 'SURFACE'}
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
