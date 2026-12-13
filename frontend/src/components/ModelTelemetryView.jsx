import React from 'react';
import { MODEL_PERFORMANCE_METRICS } from '../utils/constants';

const DATA_SOURCES = [
  { name: 'NASA MODIS FIRMS (2018–2024)', detail: '4,172,491 thermal detections', role: 'Historical ignition labels' },
  { name: 'ESA Copernicus Sentinel-2 L2A', detail: 'B04, B08, B12 (10–20m)', role: 'NDVI & NBR fuel moisture' },
  { name: 'USGS Landsat-8/9 Thermal IR', detail: 'Band 10 LST (°C)', role: 'Ground surface temperature' },
  { name: 'NASA SRTM 30m DEM', detail: '12 tiles merged & cropped', role: 'Elevation, slope & aspect' },
  { name: 'OpenStreetMap Road Network', detail: 'Vector distance transform', role: 'Firebreak & access proxy' },
];

export default function ModelTelemetryView() {
  return (
    <section className="w-full space-y-5">
      {/* Header */}
      <header className="flex flex-wrap items-end justify-between gap-4 border-b border-[#263238] pb-4">
        <div>
          <h1 className="text-lg font-bold tracking-tight text-[#F1F5F6]">
            Model Telemetry & Physics Benchmarks
          </h1>
          <p className="text-xs text-[#9AAAB2] mt-0.5">
            XGBoost spatial classifier and Rothermel cellular automata validation across Uttarakhand.
          </p>
        </div>

        <div className="text-xs font-mono-telemetry bg-[#151C1F] px-3 py-1.5 rounded-md border border-[#263238] text-[#9AAAB2]">
          GRID: <span className="text-[#F1F5F6] font-semibold">3,885 × 2,220</span> (100m)
        </div>
      </header>

      {/* Hairline-Divided Validation Strip */}
      <div className="bg-[#151C1F] border border-[#263238] rounded-lg grid grid-cols-2 lg:grid-cols-4 divide-y lg:divide-y-0 lg:divide-x divide-[#263238]">
        <div className="p-4">
          <div className="text-xs text-[#9AAAB2]">ROC-AUC Score</div>
          <div className="text-2xl font-bold font-mono-telemetry text-[#2EB872] mt-1">
            {(MODEL_PERFORMANCE_METRICS.auc * 100).toFixed(2)}%
          </div>
          <div className="text-[11px] text-[#687982] mt-0.5">Temporal holdout validation</div>
        </div>

        <div className="p-4">
          <div className="text-xs text-[#9AAAB2]">Fire Recall</div>
          <div className="text-2xl font-bold font-mono-telemetry text-[#F1F5F6] mt-1">
            {(MODEL_PERFORMANCE_METRICS.recall * 100).toFixed(1)}%
          </div>
          <div className="text-[11px] text-[#687982] mt-0.5">True positive ignition capture</div>
        </div>

        <div className="p-4">
          <div className="text-xs text-[#9AAAB2]">Spatial Resolution</div>
          <div className="text-2xl font-bold font-mono-telemetry text-[#F1F5F6] mt-1">100 m</div>
          <div className="text-[11px] text-[#687982] mt-0.5">8,624,700 cells per channel</div>
        </div>

        <div className="p-4">
          <div className="text-xs text-[#9AAAB2]">Forecast Horizon</div>
          <div className="text-2xl font-bold font-mono-telemetry text-[#F1F5F6] mt-1">12 hrs</div>
          <div className="text-[11px] text-[#687982] mt-0.5">Hourly GeoJSON isochrones</div>
        </div>
      </div>

      {/* Formulation & Ingestion */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="bg-[#151C1F] border border-[#263238] rounded-lg p-4 space-y-3">
          <h2 className="text-sm font-semibold text-[#F1F5F6] border-b border-[#263238] pb-2.5">
            Rothermel Cellular Automata Formulation
          </h2>
          <p className="text-xs text-[#9AAAB2] leading-relaxed">
            Rothermel (1972) empirical surface spread rate adapted for discrete 100m grid propagation with elliptical wind alignment:
          </p>

          <div className="bg-[#0E1315] p-3.5 rounded-md border border-[#263238] font-mono-telemetry text-xs space-y-2">
            <div className="text-[#E85D26] font-medium">
              P_spread = R_base × f(slope) × f(wind) × f(moisture) × f(temp) × f(risk)
            </div>
            <div className="text-[#9AAAB2] text-[11px] space-y-1 pt-1 border-t border-[#263238]">
              <div>f(slope)    = exp(3.0 × tan(slope_rad))</div>
              <div>f(wind)     = 1.0 + 0.3 × (wind_speed / 10.0)</div>
              <div>f(moisture) = 1.0 - 0.5 × relative_humidity</div>
              <div>f(temp)     = 1.0 + 0.15 × max(0, (temp - 30) / 20.0)</div>
              <div>Direction   = 2.5× downwind, 0.3× upwind</div>
            </div>
          </div>

          <p className="text-xs text-[#9AAAB2]">
            <strong className="text-[#F1F5F6]">Crown Fire Transition:</strong> Activates above 35°C in dense Chir Pine canopies, scaling spread velocity by 3.0×.
          </p>
        </div>

        <div className="bg-[#151C1F] border border-[#263238] rounded-lg p-4 space-y-3">
          <h2 className="text-sm font-semibold text-[#F1F5F6] border-b border-[#263238] pb-2.5">
            Multi-Source Satellite Ingestion
          </h2>

          <div className="divide-y divide-[#263238] border border-[#263238] rounded-md bg-[#0E1315]">
            {DATA_SOURCES.map((src) => (
              <div key={src.name} className="px-3.5 py-2.5 flex items-center justify-between gap-3 text-xs">
                <div>
                  <div className="font-medium text-[#F1F5F6]">{src.name}</div>
                  <div className="text-[11px] text-[#687982]">{src.role}</div>
                </div>
                <span className="font-mono-telemetry text-[11px] text-[#9AAAB2] shrink-0">
                  {src.detail}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
