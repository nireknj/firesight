import React, { useState } from 'react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Cell,
} from 'recharts';
import { MODEL_PERFORMANCE_METRICS, DISTRICT_HOTSPOTS } from '../utils/constants';
import { sound } from '../utils/sound';

export default function ExplainabilityView({ selectedDistrict, setSelectedDistrict }) {
  const [activeFeatureKey, setActiveFeatureKey] = useState('elevation');

  const currentDistrict =
    DISTRICT_HOTSPOTS.find((d) => d.id === selectedDistrict) || DISTRICT_HOTSPOTS[0];

  const chartData = MODEL_PERFORMANCE_METRICS.featuresUsed.map((f) => ({
    ...f,
    pct: +(f.importance * 100).toFixed(1),
  }));

  const activeFeature =
    MODEL_PERFORMANCE_METRICS.featuresUsed.find((f) => f.key === activeFeatureKey) ||
    MODEL_PERFORMANCE_METRICS.featuresUsed[0];

  const localShapValues = [
    {
      name: 'Elevation (SRTM DEM)',
      value: currentDistrict.elevationM >= 1000 && currentDistrict.elevationM <= 1850 ? '+0.34' : '+0.14',
      positive: true,
      note: `${currentDistrict.elevationM}m elevation — ${
        currentDistrict.elevationM >= 1000 && currentDistrict.elevationM <= 1850
          ? 'falls inside peak Chir Pine flammability belt (1,000–1,800m).'
          : 'outside core pine belt, moderate fuel continuity.'
      }`,
    },
    {
      name: 'Slope Steepness',
      value: parseInt(currentDistrict.slope, 10) >= 28 ? '+0.21' : '+0.11',
      positive: true,
      note: `${currentDistrict.slope} terrain incline accelerates convective pre-heating uphill.`,
    },
    {
      name: 'Distance to Road (OSM)',
      value: '+0.15',
      positive: true,
      note: 'Proximity to state highway corridor increases anthropogenic ignition probability.',
    },
    {
      name: 'Atmospheric Humidity (RH)',
      value: parseInt(currentDistrict.humidity, 10) <= 30 ? '+0.12' : '+0.05',
      positive: true,
      note: `${currentDistrict.humidity} relative humidity drives fine fuel desiccation.`,
    },
    {
      name: 'Surface Thermal (Landsat LST)',
      value: parseFloat(currentDistrict.temp) >= 35 ? '+0.09' : '+0.04',
      positive: true,
      note: `${currentDistrict.temp} surface temperature elevates needle litter ignition readiness.`,
    },
    {
      name: 'Normalized Burn Ratio (NBR)',
      value: '-0.04',
      positive: false,
      note: 'Residual canopy moisture provides slight dampening against crown transition.',
    },
  ];

  return (
    <section className="w-full space-y-5">
      {/* Header */}
      <header className="flex flex-wrap items-end justify-between gap-4 border-b border-[#263238] pb-4">
        <div>
          <h1 className="text-lg font-bold tracking-tight text-[#F1F5F6]">
            XGBoost TreeSHAP Attribution
          </h1>
          <p className="text-xs text-[#9AAAB2] mt-0.5">
            Global feature importance (N = 200,000 samples) and sector-level hazard drivers.
          </p>
        </div>

        <div className="flex items-center divide-x divide-[#263238] text-xs font-mono-telemetry bg-[#151C1F] px-3 py-1.5 rounded-md border border-[#263238]">
          <span className="pr-3">
            <span className="text-[#687982]">AUC </span>
            <span className="text-[#2EB872] font-semibold">
              {(MODEL_PERFORMANCE_METRICS.auc * 100).toFixed(2)}%
            </span>
          </span>
          <span className="pl-3">
            <span className="text-[#687982]">RECALL </span>
            <span className="text-[#F1F5F6] font-semibold">
              {(MODEL_PERFORMANCE_METRICS.recall * 100).toFixed(1)}%
            </span>
          </span>
        </div>
      </header>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Global Feature Importance Chart (7 Cols) */}
        <div className="lg:col-span-7 bg-[#151C1F] border border-[#263238] rounded-lg p-4 flex flex-col gap-4">
          <div className="flex items-center justify-between border-b border-[#263238] pb-3">
            <h2 className="text-sm font-semibold text-[#F1F5F6]">
              Global Mean |SHAP| Importance
            </h2>
            <span className="text-[11px] text-[#687982] font-mono-telemetry">10 CHANNELS</span>
          </div>

          <div className="h-[340px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={chartData}
                layout="vertical"
                margin={{ top: 4, right: 24, left: 10, bottom: 4 }}
              >
                <XAxis
                  type="number"
                  domain={[0, 60]}
                  tickFormatter={(v) => `${v}%`}
                  stroke="#687982"
                  fontSize={11}
                  tickLine={false}
                  axisLine={{ stroke: '#263238' }}
                />
                <YAxis
                  type="category"
                  dataKey="name"
                  width={175}
                  stroke="#9AAAB2"
                  fontSize={11}
                  tickLine={false}
                  axisLine={false}
                />
                <Tooltip
                  cursor={{ fill: 'rgba(28, 37, 41, 0.5)' }}
                  contentStyle={{
                    backgroundColor: '#151C1F',
                    borderColor: '#34444C',
                    borderRadius: '6px',
                    fontSize: '12px',
                    color: '#F1F5F6',
                  }}
                  formatter={(value) => [`${value}%`, 'Mean |SHAP|']}
                />
                <Bar
                  dataKey="pct"
                  radius={[0, 4, 4, 0]}
                  barSize={18}
                  onClick={(data) => {
                    if (data?.key) {
                      sound.select();
                      setActiveFeatureKey(data.key);
                    }
                  }}
                  style={{ cursor: 'pointer' }}
                >
                  {chartData.map((entry) => (
                    <Cell
                      key={entry.key}
                      fill={entry.key === activeFeatureKey ? '#E85D26' : '#34444C'}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>

          {/* Selected Feature Note */}
          <div className="bg-[#0E1315] border border-[#263238] rounded-md px-3.5 py-2.5 flex items-center justify-between gap-3 text-xs">
            <div>
              <span className="font-semibold text-[#F1F5F6]">{activeFeature.name}: </span>
              <span className="text-[#9AAAB2]">{activeFeature.impact}</span>
            </div>
            <span className="font-mono-telemetry font-semibold text-[#E85D26] shrink-0">
              {(activeFeature.importance * 100).toFixed(1)}%
            </span>
          </div>
        </div>

        {/* Local Sector Inspector (5 Cols) */}
        <div className="lg:col-span-5 bg-[#151C1F] border border-[#263238] rounded-lg p-4 flex flex-col gap-4">
          <div className="flex items-center justify-between border-b border-[#263238] pb-3">
            <h2 className="text-sm font-semibold text-[#F1F5F6]">Local Sector Drivers</h2>
            <span className="text-[11px] font-mono-telemetry text-[#687982]">
              {currentDistrict.lat}°N, {currentDistrict.lon}°E
            </span>
          </div>

          <div>
            <label htmlFor="shap-sector-select" className="text-xs text-[#9AAAB2] mb-1.5 block">
              Inspect Operational Sector
            </label>
            <select
              id="shap-sector-select"
              value={selectedDistrict}
              onChange={(e) => {
                sound.select();
                setSelectedDistrict(e.target.value);
              }}
              className="w-full bg-[#0E1315] border border-[#263238] focus:border-[#E85D26] rounded-md px-3 py-2 text-xs text-[#F1F5F6] focus:outline-none"
            >
              {DISTRICT_HOTSPOTS.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name} — {(d.riskScore * 100).toFixed(0)}% Risk ({d.riskLevel})
                </option>
              ))}
            </select>
          </div>

          <div className="divide-y divide-[#263238] border border-[#263238] rounded-md bg-[#0E1315]">
            {localShapValues.map((item, idx) => (
              <div key={idx} className="px-3 py-2.5 space-y-1">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-medium text-[#F1F5F6]">{item.name}</span>
                  <span
                    className={`font-mono-telemetry font-semibold ${
                      item.positive ? 'text-[#E5484D]' : 'text-[#2EB872]'
                    }`}
                  >
                    {item.value}
                  </span>
                </div>
                <p className="text-[11px] text-[#9AAAB2] leading-relaxed">{item.note}</p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
