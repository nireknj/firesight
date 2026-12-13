import React, { useState } from 'react';
import { Download, Check } from 'lucide-react';
import { DISTRICT_HOTSPOTS } from '../utils/constants';
import { sound } from '../utils/sound';

export default function ResourceDispatchView() {
  const [dispatchedSectors, setDispatchedSectors] = useState({});
  const [severityFilter, setSeverityFilter] = useState('ALL');
  const [downloadSuccess, setDownloadSuccess] = useState(false);

  const toggleDispatch = (id) => {
    sound.alert();
    setDispatchedSectors((prev) => ({
      ...prev,
      [id]: !prev[id],
    }));
  };

  const filteredSectors = DISTRICT_HOTSPOTS.filter(
    (d) => severityFilter === 'ALL' || d.riskLevel === severityFilter
  );

  const dispatchedCount = Object.values(dispatchedSectors).filter(Boolean).length;
  const totalPersonnel = DISTRICT_HOTSPOTS.reduce((acc, d) => acc + d.recommendedPersonnel, 0);
  const totalTankers = DISTRICT_HOTSPOTS.reduce((acc, d) => acc + d.recommendedTankers, 0);

  const handleExportBrief = () => {
    sound.click();
    const incidentData = {
      agency: 'Uttarakhand State Forest Department & USDMA Command',
      generated_at: new Date().toISOString(),
      active_sectors: DISTRICT_HOTSPOTS.map((d) => ({
        sector: d.name,
        coordinates: [d.lat, d.lon],
        risk_index: d.riskScore,
        severity: d.riskLevel,
        slope: d.slope,
        assigned_personnel: d.recommendedPersonnel,
        assigned_tankers: d.recommendedTankers,
        dispatched: !!dispatchedSectors[d.id],
      })),
      total_standby_crews: totalPersonnel,
      total_tankers: totalTankers,
      corridor_protection: 'Jim Corbett National Park Buffer Active',
    };

    const blob = new Blob([JSON.stringify(incidentData, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `FireSight_Incident_Dispatch_${Date.now()}.json`;
    a.click();
    URL.revokeObjectURL(url);

    setDownloadSuccess(true);
    setTimeout(() => setDownloadSuccess(false), 3000);
  };

  return (
    <section className="w-full space-y-5">
      {/* Header */}
      <header className="flex flex-wrap items-end justify-between gap-4 border-b border-[#263238] pb-4">
        <div>
          <h1 className="text-lg font-bold tracking-tight text-[#F1F5F6]">
            Crew & Resource Dispatch
          </h1>
          <p className="text-xs text-[#9AAAB2] mt-0.5">
            State Forest Department & NDRF staging derived from 100m hazard scores and Rothermel spread vectors.
          </p>
        </div>

        <button
          onClick={handleExportBrief}
          className="px-3.5 py-2 rounded-md bg-[#1C2529] hover:bg-[#222D32] border border-[#34444C] text-[#F1F5F6] text-xs font-medium flex items-center gap-2 transition-colors"
        >
          {downloadSuccess ? (
            <Check className="w-3.5 h-3.5 text-[#2EB872]" />
          ) : (
            <Download className="w-3.5 h-3.5 text-[#9AAAB2]" />
          )}
          <span>{downloadSuccess ? 'Brief Exported' : 'Export Incident Brief (JSON)'}</span>
        </button>
      </header>

      {/* Hairline-divided Operational Summary + Filter Bar */}
      <div className="bg-[#151C1F] border border-[#263238] rounded-lg px-4 py-3 flex flex-wrap items-center justify-between gap-4">
        <div className="flex flex-wrap items-center divide-x divide-[#263238] text-xs">
          <div className="pr-4">
            <span className="text-[#687982]">Dispatched: </span>
            <span className="font-mono-telemetry font-semibold text-[#F1F5F6]">
              {dispatchedCount} / {DISTRICT_HOTSPOTS.length} sectors
            </span>
          </div>
          <div className="px-4">
            <span className="text-[#687982]">QRT Personnel: </span>
            <span className="font-mono-telemetry font-semibold text-[#F1F5F6]">
              {totalPersonnel}
            </span>
          </div>
          <div className="pl-4">
            <span className="text-[#687982]">Water Tankers: </span>
            <span className="font-mono-telemetry font-semibold text-[#F1F5F6]">
              {totalTankers} units
            </span>
          </div>
        </div>

        <div className="flex items-center gap-1 bg-[#0E1315] p-1 rounded-md border border-[#263238] text-xs">
          {['ALL', 'CRITICAL', 'ELEVATED', 'MODERATE'].map((level) => (
            <button
              key={level}
              onClick={() => {
                sound.click();
                setSeverityFilter(level);
              }}
              className={`px-2.5 py-1 rounded text-[11px] font-medium transition-colors ${
                severityFilter === level
                  ? 'bg-[#1C2529] text-[#F1F5F6]'
                  : 'text-[#687982] hover:text-[#F1F5F6]'
              }`}
            >
              {level === 'ALL' ? 'All Sectors' : level}
            </button>
          ))}
        </div>
      </div>

      {/* Operational Threat Matrix Table */}
      <div className="bg-[#151C1F] border border-[#263238] rounded-lg overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-[#263238] bg-[#0E1315] text-[#687982] uppercase text-[10px] font-mono-telemetry">
                <th className="py-3 px-4 font-medium">Sector / Coordinates</th>
                <th className="py-3 px-4 font-medium">Risk Index</th>
                <th className="py-3 px-4 font-medium">Terrain & Weather</th>
                <th className="py-3 px-4 font-medium">Fuel Canopy</th>
                <th className="py-3 px-4 font-medium">Crew</th>
                <th className="py-3 px-4 font-medium">Tankers</th>
                <th className="py-3 px-4 text-right font-medium">Dispatch</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#263238]">
              {filteredSectors.map((district) => {
                const isCritical = district.riskLevel === 'CRITICAL';
                const isElevated = district.riskLevel === 'ELEVATED';
                const isDispatched = !!dispatchedSectors[district.id];

                return (
                  <tr key={district.id} className="hover:bg-[#1C2529]/45 transition-colors">
                    <td className="py-3 px-4">
                      <div className="font-semibold text-[#F1F5F6]">{district.name}</div>
                      <div className="text-[11px] text-[#687982] font-mono-telemetry mt-0.5">
                        {district.lat}°N, {district.lon}°E
                      </div>
                    </td>
                    <td className="py-3 px-4">
                      <span
                        className={`inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-mono-telemetry font-medium ${
                          isCritical
                            ? 'bg-[#E5484D]/15 text-[#E5484D] border border-[#E5484D]/30'
                            : isElevated
                            ? 'bg-[#F5A623]/15 text-[#F5A623] border border-[#F5A623]/30'
                            : 'bg-[#2EB872]/15 text-[#2EB872] border border-[#2EB872]/30'
                        }`}
                      >
                        {(district.riskScore * 100).toFixed(0)}% · {district.riskLevel}
                      </span>
                    </td>
                    <td className="py-3 px-4 font-mono-telemetry text-[#F1F5F6]">
                      <div>{district.slope} slope</div>
                      <div className="text-[11px] text-[#9AAAB2]">
                        {district.temp} · {district.humidity} RH
                      </div>
                    </td>
                    <td className="py-3 px-4 text-[#9AAAB2]">{district.fuelType}</td>
                    <td className="py-3 px-4 font-mono-telemetry font-medium text-[#F1F5F6]">
                      {district.recommendedPersonnel} QRT
                    </td>
                    <td className="py-3 px-4 font-mono-telemetry font-medium text-[#F1F5F6]">
                      {district.recommendedTankers} units
                    </td>
                    <td className="py-3 px-4 text-right">
                      <button
                        onClick={() => toggleDispatch(district.id)}
                        className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${
                          isDispatched
                            ? 'bg-[#2EB872]/15 text-[#2EB872] border border-[#2EB872]/40 hover:bg-[#2EB872]/25'
                            : 'bg-[#E85D26] hover:bg-[#F26D38] text-white'
                        }`}
                      >
                        {isDispatched ? 'Dispatched' : 'Dispatch'}
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  );
}
