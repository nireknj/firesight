import React from 'react';
import { Wind, Thermometer, Droplets, Compass, Play, RefreshCw } from 'lucide-react';
import { sound } from '../utils/sound';

export default function WeatherControls({
  weatherParams,
  setWeatherParams,
  onRunSimulation,
  isSimulating,
}) {
  const { windSpeed, windDirection, temperature, humidity } = weatherParams;

  const getCardinalDirection = (deg) => {
    const directions = ['N', 'NNE', 'NE', 'ENE', 'E', 'ESE', 'SE', 'SSE', 'S', 'SSW', 'SW', 'WSW', 'W', 'WNW', 'NW', 'NNW'];
    const index = Math.round((deg % 360) / 22.5) % 16;
    return directions[index];
  };

  const windMultiplier = (1.0 + 0.3 * (windSpeed / 10.0)).toFixed(2);
  const moistureMultiplier = Math.max(0.1, 1.0 - 0.5 * (humidity / 100)).toFixed(2);
  const tempMultiplier = (1.0 + 0.15 * Math.max(0, (temperature - 30) / 20.0)).toFixed(2);

  return (
    <div className="w-full bg-[#151C1F] border border-[#263238] rounded-lg p-4 flex flex-col gap-4 h-full">
      {/* Header + Live Wind Rose */}
      <div className="flex items-center justify-between gap-3 border-b border-[#263238] pb-3">
        <div>
          <h2 className="text-sm font-semibold text-[#F1F5F6]">Atmospheric Coupling</h2>
          <p className="text-xs text-[#9AAAB2] mt-0.5">
            Rothermel environmental inputs (OpenWeather / IMD)
          </p>
        </div>

        {/* Live Vector Wind Compass */}
        <div className="flex items-center gap-2.5 bg-[#0E1315] border border-[#263238] rounded-md px-2.5 py-1.5">
          <svg width="28" height="28" viewBox="0 0 32 32" className="shrink-0" aria-hidden="true">
            <circle cx="16" cy="16" r="13" fill="none" stroke="#263238" strokeWidth="1.5" />
            <text x="16" y="7" textAnchor="middle" fill="#687982" fontSize="6" fontFamily="monospace">N</text>
            <g transform={`rotate(${windDirection} 16 16)`}>
              <polygon points="16,5 19,16 16,13 13,16" fill="#38BDF8" />
              <line x1="16" y1="13" x2="16" y2="25" stroke="#687982" strokeWidth="1.5" strokeLinecap="round" />
            </g>
          </svg>
          <div className="text-xs font-mono-telemetry leading-tight">
            <div className="text-[#F1F5F6] font-semibold">{getCardinalDirection(windDirection)}</div>
            <div className="text-[10px] text-[#687982]">{windDirection}°</div>
          </div>
        </div>
      </div>

      {/* Controls Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <div className="bg-[#0E1315] border border-[#263238] rounded-md p-3 space-y-2">
          <div className="flex justify-between items-center text-xs">
            <span className="flex items-center gap-1.5 text-[#9AAAB2] font-medium">
              <Wind className="w-3.5 h-3.5 text-[#38BDF8]" /> Wind Velocity
            </span>
            <span className="font-mono-telemetry font-semibold text-[#F1F5F6]">
              {windSpeed} m/s
            </span>
          </div>
          <input
            type="range"
            min="0"
            max="25"
            step="0.5"
            value={windSpeed}
            onChange={(e) =>
              setWeatherParams((prev) => ({ ...prev, windSpeed: parseFloat(e.target.value) }))
            }
            aria-label="Wind speed in meters per second"
            className="fs-range"
          />
          <div className="flex justify-between text-[10px] text-[#687982] font-mono-telemetry">
            <span>0 m/s</span>
            <span>{(windSpeed * 3.6).toFixed(0)} km/h</span>
            <span>25 m/s</span>
          </div>
        </div>

        <div className="bg-[#0E1315] border border-[#263238] rounded-md p-3 space-y-2">
          <div className="flex justify-between items-center text-xs">
            <span className="flex items-center gap-1.5 text-[#9AAAB2] font-medium">
              <Compass className="w-3.5 h-3.5 text-[#38BDF8]" /> Wind Heading
            </span>
            <span className="font-mono-telemetry font-semibold text-[#F1F5F6]">
              {windDirection}° ({getCardinalDirection(windDirection)})
            </span>
          </div>
          <input
            type="range"
            min="0"
            max="360"
            step="5"
            value={windDirection}
            onChange={(e) =>
              setWeatherParams((prev) => ({ ...prev, windDirection: parseFloat(e.target.value) }))
            }
            aria-label="Wind direction in degrees"
            className="fs-range"
          />
          <div className="flex justify-between text-[10px] text-[#687982] font-mono-telemetry">
            <span>0° N</span>
            <span>180° S</span>
            <span>360°</span>
          </div>
        </div>

        <div className="bg-[#0E1315] border border-[#263238] rounded-md p-3 space-y-2">
          <div className="flex justify-between items-center text-xs">
            <span className="flex items-center gap-1.5 text-[#9AAAB2] font-medium">
              <Thermometer className="w-3.5 h-3.5 text-[#E85D26]" /> Air Temperature
            </span>
            <span className="font-mono-telemetry font-semibold text-[#F1F5F6]">
              {temperature}°C
            </span>
          </div>
          <input
            type="range"
            min="15"
            max="45"
            step="0.5"
            value={temperature}
            onChange={(e) =>
              setWeatherParams((prev) => ({ ...prev, temperature: parseFloat(e.target.value) }))
            }
            aria-label="Air temperature in Celsius"
            className="fs-range"
          />
          <div className="flex justify-between text-[10px] text-[#687982] font-mono-telemetry">
            <span>15°C</span>
            <span>35°C Crown</span>
            <span>45°C</span>
          </div>
        </div>

        <div className="bg-[#0E1315] border border-[#263238] rounded-md p-3 space-y-2">
          <div className="flex justify-between items-center text-xs">
            <span className="flex items-center gap-1.5 text-[#9AAAB2] font-medium">
              <Droplets className="w-3.5 h-3.5 text-[#38BDF8]" /> Rel. Humidity
            </span>
            <span className="font-mono-telemetry font-semibold text-[#F1F5F6]">
              {humidity}%
            </span>
          </div>
          <input
            type="range"
            min="10"
            max="90"
            step="1"
            value={humidity}
            onChange={(e) =>
              setWeatherParams((prev) => ({ ...prev, humidity: parseFloat(e.target.value) }))
            }
            aria-label="Relative humidity percentage"
            className="fs-range"
          />
          <div className="flex justify-between text-[10px] text-[#687982] font-mono-telemetry">
            <span>10% Dry</span>
            <span>50%</span>
            <span>90% Wet</span>
          </div>
        </div>
      </div>

      {/* Multipliers & Action */}
      <div className="bg-[#0E1315] border border-[#263238] rounded-md px-3 py-2.5 flex flex-wrap items-center justify-between gap-3 mt-auto">
        <div className="flex items-center gap-3 text-[11px] font-mono-telemetry text-[#9AAAB2]">
          <span>
            f(W) <strong className="text-[#F1F5F6]">{windMultiplier}x</strong>
          </span>
          <span>
            f(M) <strong className="text-[#F1F5F6]">{moistureMultiplier}x</strong>
          </span>
          <span>
            f(T) <strong className="text-[#F1F5F6]">{tempMultiplier}x</strong>
          </span>
        </div>

        <button
          onClick={() => {
            sound.ignite();
            onRunSimulation();
          }}
          disabled={isSimulating}
          className="px-3.5 py-1.5 rounded-md bg-[#E85D26] hover:bg-[#F26D38] text-white font-medium text-xs flex items-center gap-1.5 disabled:opacity-50 transition-colors"
        >
          {isSimulating ? (
            <>
              <RefreshCw className="w-3.5 h-3.5 animate-spin" />
              <span>Computing...</span>
            </>
          ) : (
            <>
              <Play className="w-3.5 h-3.5 fill-current" />
              <span>Recalculate Spread</span>
            </>
          )}
        </button>
      </div>
    </div>
  );
}
