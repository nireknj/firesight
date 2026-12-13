import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { AlertTriangle, X, ShieldAlert, CheckCircle } from 'lucide-react';
import { DISTRICT_HOTSPOTS } from '../utils/constants';
import { sound } from '../utils/sound';

export default function EmergencyAlertModal({ isOpen, onClose, onSelectDistrict }) {
  if (!isOpen) return null;

  return (
    <AnimatePresence>
      <div
        className="fixed inset-0 z-[9999] flex items-center justify-center p-4 bg-black/75"
        role="dialog"
        aria-modal="true"
        aria-labelledby="alert-modal-title"
      >
        <motion.div
          initial={{ opacity: 0, scale: 0.98 }}
          animate={{ opacity: 1, scale: 1 }}
          exit={{ opacity: 0, scale: 0.98 }}
          transition={{ duration: 0.15 }}
          className="relative w-full max-w-xl bg-[#151C1F] border border-[#34444C] rounded-lg p-5 shadow-2xl overflow-hidden"
        >
          <div className="flex items-center justify-between border-b border-[#263238] pb-3.5 mb-4">
            <div className="flex items-center gap-3">
              <div className="flex items-center justify-center w-8 h-8 rounded-md bg-[#E5484D]/15 border border-[#E5484D]/35 text-[#E5484D]">
                <ShieldAlert className="w-4 h-4" />
              </div>
              <div>
                <h3 id="alert-modal-title" className="text-sm font-bold text-[#F1F5F6] flex items-center gap-2">
                  <span>Wildfire Hazard Advisory</span>
                  <span className="px-1.5 py-0.5 rounded bg-[#E5484D]/20 text-[#E5484D] text-[10px] font-mono-telemetry font-semibold">
                    SEV-1
                  </span>
                </h3>
                <p className="text-xs text-[#9AAAB2]">
                  USDMA & State Forest Department Directives
                </p>
              </div>
            </div>

            <button
              onClick={() => {
                sound.click();
                onClose();
              }}
              aria-label="Close advisory modal"
              className="p-1.5 rounded-md bg-[#0E1315] text-[#9AAAB2] hover:text-[#F1F5F6] border border-[#263238] transition-colors"
            >
              <X className="w-4 h-4" />
            </button>
          </div>

          <div className="space-y-4 max-h-[60vh] overflow-y-auto pr-1">
            <div className="p-3.5 rounded-md bg-[#E5484D]/10 border border-[#E5484D]/30 text-xs text-[#F1F5F6] space-y-1">
              <div className="font-semibold flex items-center gap-1.5 text-[#E5484D]">
                <AlertTriangle className="w-3.5 h-3.5" />
                <span>Crown Fire Risk Advisory in Effect</span>
              </div>
              <p className="text-[#9AAAB2] leading-relaxed">
                Severe fine-fuel desiccation (pine needle moisture &lt; 5%) with 37°C daytime temperatures and 24% RH across Garhwal & Kumaon pine belts. Preventive counter-firing and crew staging active.
              </p>
            </div>

            <div className="space-y-2">
              <div className="text-xs font-semibold text-[#9AAAB2]">Priority Intervention Sectors</div>
              <div className="divide-y divide-[#263238] border border-[#263238] rounded-md bg-[#0E1315]">
                {DISTRICT_HOTSPOTS.filter((d) => d.riskLevel === 'CRITICAL').map((spot) => (
                  <div key={spot.id} className="p-3 flex items-center justify-between gap-3 text-xs">
                    <div>
                      <div className="font-semibold text-[#F1F5F6]">{spot.name}</div>
                      <div className="text-[11px] text-[#9AAAB2] font-mono-telemetry mt-0.5">
                        Slope {spot.slope} · Risk {(spot.riskScore * 100).toFixed(0)}%
                      </div>
                    </div>
                    <button
                      onClick={() => {
                        sound.select();
                        onSelectDistrict(spot.id);
                        onClose();
                      }}
                      className="px-3 py-1.5 rounded-md bg-[#1C2529] hover:bg-[#222D32] text-[#F1F5F6] font-medium text-xs border border-[#34444C] transition-colors shrink-0"
                    >
                      Locate on Map
                    </button>
                  </div>
                ))}
              </div>
            </div>

            <div className="p-3.5 rounded-md bg-[#0E1315] border border-[#263238] text-xs space-y-1.5">
              <div className="font-semibold text-[#F1F5F6] flex items-center gap-1.5">
                <CheckCircle className="w-3.5 h-3.5 text-[#2EB872]" />
                <span>Standard Incident Protocol</span>
              </div>
              <ul className="list-disc list-inside text-[11px] text-[#9AAAB2] space-y-1">
                <li>Maintain controlled counter-firing lines along designated OSM road firebreaks.</li>
                <li>Stage mountain water tenders at crest ridges in Pauri & Binsar wildlife corridors.</li>
                <li>Run thermal IR drone sweeps for rapid spotting of secondary ignitions.</li>
              </ul>
            </div>
          </div>

          <div className="mt-4 pt-3 border-t border-[#263238] flex justify-end">
            <button
              onClick={() => {
                sound.click();
                onClose();
              }}
              className="px-3.5 py-1.5 rounded-md bg-[#1C2529] hover:bg-[#222D32] text-[#F1F5F6] text-xs font-medium border border-[#34444C] transition-colors"
            >
              Acknowledge & Close
            </button>
          </div>
        </motion.div>
      </div>
    </AnimatePresence>
  );
}
