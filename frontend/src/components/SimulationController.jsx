import React, { useEffect } from 'react';
import { Play, Pause, RotateCcw, SkipBack, SkipForward } from 'lucide-react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  ReferenceLine,
} from 'recharts';
import { sound } from '../utils/sound';

export default function SimulationController({
  currentHour,
  setCurrentHour,
  maxHour = 12,
  simRunning,
  setSimRunning,
  playbackSpeed,
  setPlaybackSpeed,
  burnedData = [],
  showChart = false,
}) {
  useEffect(() => {
    let interval = null;
    if (simRunning) {
      interval = setInterval(() => {
        setCurrentHour((prev) => {
          if (prev >= maxHour) {
            setSimRunning(false);
            return prev;
          }
          sound.playBeep(600 + prev * 80, 'sine', 0.05, 0.08);
          return prev + 1;
        });
      }, 1000 / playbackSpeed);
    }
    return () => clearInterval(interval);
  }, [simRunning, maxHour, playbackSpeed, setCurrentHour, setSimRunning]);

  const currentStats = burnedData[currentHour] || {
    hour: currentHour,
    burned_cells: currentHour === 0 ? 1 : Math.round(Math.pow(currentHour + 1, 2.3) * 12),
    burned_km2: currentHour === 0 ? 0.01 : +(Math.pow(currentHour + 1, 2.3) * 0.12).toFixed(2),
  };

  const burnedHectares = (currentStats.burned_km2 * 100).toFixed(0);
  const spreadRate = currentHour > 0 ? (currentStats.burned_km2 / currentHour).toFixed(2) : '0.00';
  const isExtremeCrown = currentHour >= 5 && currentStats.burned_km2 > 8;

  return (
    <div className="w-full bg-[#151C1F] border border-[#263238] rounded-lg p-4 flex flex-col gap-4 h-full">
      {/* Header & Hairline Readout Strip */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#263238] pb-3">
        <div>
          <h2 className="text-sm font-semibold text-[#F1F5F6]">Spread Timeline</h2>
          <p className="text-xs text-[#9AAAB2] mt-0.5">
            100m Cellular Automata · T+{String(currentHour).padStart(2, '0')}:00 hrs
          </p>
        </div>

        <div className="flex items-center divide-x divide-[#263238] text-xs font-mono-telemetry bg-[#0E1315] border border-[#263238] rounded-md px-3 py-1.5">
          <div className="pr-3">
            <div className="text-[10px] text-[#687982] font-sans">Burned</div>
            <div className="font-semibold text-[#F1F5F6]">
              {currentStats.burned_km2} km²{' '}
              <span className="text-[#687982] font-normal">({burnedHectares} ha)</span>
            </div>
          </div>
          <div className="px-3">
            <div className="text-[10px] text-[#687982] font-sans">Rate</div>
            <div className="font-semibold text-[#F1F5F6]">{spreadRate} km²/h</div>
          </div>
          <div className="pl-3">
            <div className="text-[10px] text-[#687982] font-sans">Regime</div>
            <div className={`font-semibold ${isExtremeCrown ? 'text-[#E5484D]' : 'text-[#2EB872]'}`}>
              {isExtremeCrown ? 'CROWN' : 'SURFACE'}
            </div>
          </div>
        </div>
      </div>

      {/* Burned Area Progression Chart */}
      {showChart && burnedData.length > 0 && (
        <div className="h-36 w-full bg-[#0E1315] border border-[#263238] rounded-md p-2.5">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={burnedData} margin={{ top: 6, right: 8, left: -18, bottom: 0 }}>
              <defs>
                <linearGradient id="burnAreaGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#E85D26" stopOpacity={0.45} />
                  <stop offset="95%" stopColor="#E85D26" stopOpacity={0.02} />
                </linearGradient>
              </defs>
              <XAxis
                dataKey="hour"
                tickFormatter={(v) => `H${v}`}
                stroke="#687982"
                fontSize={10}
                tickLine={false}
                axisLine={{ stroke: '#263238' }}
              />
              <YAxis
                stroke="#687982"
                fontSize={10}
                tickLine={false}
                axisLine={false}
                tickFormatter={(v) => `${v}`}
              />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#151C1F',
                  borderColor: '#34444C',
                  borderRadius: '6px',
                  fontSize: '11px',
                  color: '#F1F5F6',
                }}
                formatter={(value) => [`${value} km²`, 'Burned Area']}
                labelFormatter={(label) => `Hour T+${label}`}
              />
              <ReferenceLine x={currentHour} stroke="#F1F5F6" strokeDasharray="3 3" strokeOpacity={0.6} />
              <Area
                type="monotone"
                dataKey="burned_km2"
                stroke="#E85D26"
                strokeWidth={2}
                fill="url(#burnAreaGrad)"
                isAnimationActive={false}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* 12-Hour Timeline Slider */}
      <div className="flex flex-col gap-2">
        <div className="flex justify-between items-center text-[11px] font-mono-telemetry text-[#9AAAB2]">
          <span>T+0h Ignition</span>
          <span className="text-[#F1F5F6] font-medium">
            Hour {currentHour} / {maxHour}
          </span>
          <span>T+{maxHour}h Perimeter</span>
        </div>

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
          aria-label="Simulation hour slider"
          className="fs-range"
        />

        <div className="flex justify-between text-[10px] font-mono-telemetry px-0.5">
          {Array.from({ length: maxHour + 1 }).map((_, idx) => (
            <button
              key={idx}
              onClick={() => {
                sound.click();
                setCurrentHour(idx);
              }}
              className={`px-1 py-0.5 rounded transition-colors ${
                currentHour === idx
                  ? 'text-[#E85D26] font-semibold bg-[#E85D26]/10'
                  : 'text-[#687982] hover:text-[#F1F5F6]'
              }`}
            >
              {idx}
            </button>
          ))}
        </div>
      </div>

      {/* Playback Controls & Speed */}
      <div className="flex flex-wrap items-center justify-between gap-3 pt-1 mt-auto">
        <div className="flex items-center gap-1.5">
          <button
            onClick={() => {
              sound.click();
              setCurrentHour(0);
              setSimRunning(false);
            }}
            className="p-1.5 rounded-md bg-[#1C2529] hover:bg-[#222D32] text-[#9AAAB2] hover:text-[#F1F5F6] border border-[#263238] transition-colors"
            title="Reset"
            aria-label="Reset simulation"
          >
            <RotateCcw className="w-3.5 h-3.5" />
          </button>

          <button
            onClick={() => {
              sound.click();
              setCurrentHour((prev) => Math.max(0, prev - 1));
            }}
            disabled={currentHour === 0}
            className="p-1.5 rounded-md bg-[#1C2529] hover:bg-[#222D32] disabled:opacity-35 text-[#9AAAB2] hover:text-[#F1F5F6] border border-[#263238] transition-colors"
            title="Previous hour"
            aria-label="Step back one hour"
          >
            <SkipBack className="w-3.5 h-3.5" />
          </button>

          <button
            onClick={() => {
              sound.select();
              if (currentHour >= maxHour) setCurrentHour(0);
              setSimRunning(!simRunning);
            }}
            className={`px-3.5 py-1.5 rounded-md font-medium text-xs flex items-center gap-1.5 transition-colors ${
              simRunning
                ? 'bg-[#F5A623] hover:bg-[#F5A623]/90 text-[#0E1315]'
                : 'bg-[#E85D26] hover:bg-[#F26D38] text-white'
            }`}
          >
            {simRunning ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5 fill-current" />}
            <span>{simRunning ? 'Pause' : 'Play Spread'}</span>
          </button>

          <button
            onClick={() => {
              sound.click();
              setCurrentHour((prev) => Math.min(maxHour, prev + 1));
            }}
            disabled={currentHour === maxHour}
            className="p-1.5 rounded-md bg-[#1C2529] hover:bg-[#222D32] disabled:opacity-35 text-[#9AAAB2] hover:text-[#F1F5F6] border border-[#263238] transition-colors"
            title="Next hour"
            aria-label="Step forward one hour"
          >
            <SkipForward className="w-3.5 h-3.5" />
          </button>
        </div>

        <div className="flex items-center gap-1 bg-[#0E1315] p-0.5 rounded-md border border-[#263238] text-xs font-mono-telemetry">
          <span className="text-[#687982] text-[10px] px-2">SPEED</span>
          {[1, 2, 4].map((spd) => (
            <button
              key={spd}
              onClick={() => {
                sound.click();
                setPlaybackSpeed(spd);
              }}
              className={`px-2 py-0.5 rounded text-xs transition-colors ${
                playbackSpeed === spd
                  ? 'bg-[#1C2529] text-[#F1F5F6] font-semibold'
                  : 'text-[#687982] hover:text-[#F1F5F6]'
              }`}
            >
              {spd}x
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
