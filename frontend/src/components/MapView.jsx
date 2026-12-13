import React, { useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import { Layers, Crosshair, RotateCcw } from 'lucide-react';
import { DISTRICT_HOTSPOTS, MAP_CENTER, DEFAULT_ZOOM, UTTARAKHAND_BOUNDS } from '../utils/constants';
import { sound } from '../utils/sound';

export default function MapView({
  simulationFrame,
  currentHour,
  ignitionPoint,
  setIgnitionPoint,
  clickToIgniteMode,
  setClickToIgniteMode,
  selectedDistrict,
  setSelectedDistrict,
  onIgnitionTrigger,
  heightClass = 'h-[520px] lg:h-[600px]',
}) {
  const mapContainerRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const layersRef = useRef({
    satellite: null,
    darkTopo: null,
    simulationGroup: null,
    hotspotsGroup: null,
    ignitionMarker: null,
  });

  const prevStyleRef = useRef('satellite');
  const prevDistrictRef = useRef(selectedDistrict);

  const [baseMapStyle, setBaseMapStyle] = useState('satellite'); // 'satellite' | 'dark'
  const [showSimOverlay, setShowSimOverlay] = useState(true);
  const [showHotspots, setShowHotspots] = useState(true);

  // Initialize Leaflet Map
  useEffect(() => {
    if (!mapContainerRef.current || mapInstanceRef.current) return;

    const initialCenter = ignitionPoint ? [ignitionPoint.lat, ignitionPoint.lon] : MAP_CENTER;

    const map = L.map(mapContainerRef.current, {
      center: initialCenter,
      zoom: DEFAULT_ZOOM,
      minZoom: 6,
      maxZoom: 16,
      zoomControl: false,
    });

    L.control.zoom({ position: 'bottomright' }).addTo(map);

    const satelliteLayer = L.tileLayer(
      'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
      {
        attribution: 'Esri World Imagery',
        maxZoom: 18,
      }
    );

    const darkTopoLayer = L.tileLayer(
      'https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png',
      {
        attribution: 'CARTO Dark Matter',
        maxZoom: 18,
        subdomains: 'abcd',
      }
    );

    satelliteLayer.addTo(map);

    layersRef.current.satellite = satelliteLayer;
    layersRef.current.darkTopo = darkTopoLayer;
    layersRef.current.hotspotsGroup = L.layerGroup().addTo(map);
    layersRef.current.simulationGroup = L.layerGroup().addTo(map);

    mapInstanceRef.current = map;

    const timer = setTimeout(() => map.invalidateSize(), 100);
    const handleResize = () => map.invalidateSize();
    window.addEventListener('resize', handleResize);

    return () => {
      clearTimeout(timer);
      window.removeEventListener('resize', handleResize);
      map.remove();
      mapInstanceRef.current = null;
    };
  }, []);

  // Switch Base Layer
  useEffect(() => {
    if (!mapInstanceRef.current) return;
    if (prevStyleRef.current === baseMapStyle) return;
    prevStyleRef.current = baseMapStyle;

    const map = mapInstanceRef.current;
    if (baseMapStyle === 'satellite') {
      if (layersRef.current.darkTopo && map.hasLayer(layersRef.current.darkTopo)) {
        map.removeLayer(layersRef.current.darkTopo);
      }
      if (layersRef.current.satellite && !map.hasLayer(layersRef.current.satellite)) {
        layersRef.current.satellite.addTo(map);
      }
    } else {
      if (layersRef.current.satellite && map.hasLayer(layersRef.current.satellite)) {
        map.removeLayer(layersRef.current.satellite);
      }
      if (layersRef.current.darkTopo && !map.hasLayer(layersRef.current.darkTopo)) {
        layersRef.current.darkTopo.addTo(map);
      }
    }
  }, [baseMapStyle]);

  // Click-to-ignite map listener
  useEffect(() => {
    if (!mapInstanceRef.current) return;
    const map = mapInstanceRef.current;

    const handleMapClick = (e) => {
      if (!clickToIgniteMode) return;
      const { lat, lng } = e.latlng;
      sound.ignite();

      const clampedLat = Math.min(UTTARAKHAND_BOUNDS.north, Math.max(UTTARAKHAND_BOUNDS.south, lat));
      const clampedLon = Math.min(UTTARAKHAND_BOUNDS.east, Math.max(UTTARAKHAND_BOUNDS.west, lng));

      const newPoint = {
        lat: parseFloat(clampedLat.toFixed(4)),
        lon: parseFloat(clampedLon.toFixed(4)),
      };
      setIgnitionPoint(newPoint);
      setClickToIgniteMode(false);

      if (onIgnitionTrigger) {
        onIgnitionTrigger(newPoint);
      }
    };

    map.on('click', handleMapClick);
    return () => {
      map.off('click', handleMapClick);
    };
  }, [clickToIgniteMode, onIgnitionTrigger, setIgnitionPoint, setClickToIgniteMode]);

  // Update Ignition Marker (Crisp vector target SVG, no emoji)
  useEffect(() => {
    if (!mapInstanceRef.current) return;
    const map = mapInstanceRef.current;

    if (layersRef.current.ignitionMarker) {
      map.removeLayer(layersRef.current.ignitionMarker);
      layersRef.current.ignitionMarker = null;
    }

    if (ignitionPoint) {
      const customIcon = L.divIcon({
        className: 'custom-ignition-marker',
        html: `
          <div style="display:flex;align-items:center;justify-content:center;width:28px;height:28px;border-radius:50%;background:rgba(232,93,38,0.22);border:2px solid #E85D26;box-shadow:0 2px 8px rgba(0,0,0,0.6);">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#F1F5F6" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
              <circle cx="12" cy="12" r="3"></circle>
              <line x1="12" y1="2" x2="12" y2="6"></line>
              <line x1="12" y1="18" x2="12" y2="22"></line>
              <line x1="2" y1="12" x2="6" y2="12"></line>
              <line x1="18" y1="12" x2="22" y2="12"></line>
            </svg>
          </div>
        `,
        iconSize: [28, 28],
        iconAnchor: [14, 14],
      });

      const marker = L.marker([ignitionPoint.lat, ignitionPoint.lon], { icon: customIcon }).addTo(map);
      marker.bindPopup(`
        <div class="text-xs p-1 font-mono-telemetry">
          <div class="font-semibold text-[#E85D26]">IGNITION ORIGIN</div>
          <div class="text-[#F1F5F6] mt-1">
            <div>LAT: ${ignitionPoint.lat}° N</div>
            <div>LON: ${ignitionPoint.lon}° E</div>
          </div>
          <div class="mt-1 text-[10px] text-[#9AAAB2] font-sans">Rothermel CA simulation active</div>
        </div>
      `);
      layersRef.current.ignitionMarker = marker;
    }
  }, [ignitionPoint]);

  // Render Hotspots Markers
  useEffect(() => {
    if (!layersRef.current.hotspotsGroup) return;
    const group = layersRef.current.hotspotsGroup;
    group.clearLayers();

    if (!showHotspots) return;

    DISTRICT_HOTSPOTS.forEach((spot) => {
      const isCritical = spot.riskLevel === 'CRITICAL';
      const isElevated = spot.riskLevel === 'ELEVATED';
      const markerBg = isCritical ? '#E5484D' : isElevated ? '#F5A623' : '#2EB872';

      const customIcon = L.divIcon({
        className: 'custom-hotspot-pin',
        html: `
          <div style="position:relative;cursor:pointer;">
            <div style="width:12px;height:12px;border-radius:50%;background:${markerBg};border:2px solid #F1F5F6;box-shadow:0 2px 6px rgba(0,0,0,0.55);"></div>
            <span style="position:absolute;top:15px;left:50%;transform:translateX(-50%);padding:1px 5px;border-radius:4px;background:#151C1F;color:#F1F5F6;font-size:10px;font-family:'JetBrains Mono',monospace;border:1px solid #263238;white-space:nowrap;pointer-events:none;box-shadow:0 2px 6px rgba(0,0,0,0.4);">
              ${spot.shortName}
            </span>
          </div>
        `,
        iconSize: [14, 14],
        iconAnchor: [7, 7],
      });

      const marker = L.marker([spot.lat, spot.lon], { icon: customIcon });
      marker.on('click', () => {
        sound.click();
        setSelectedDistrict(spot.id);
      });

      marker.bindPopup(`
        <div class="text-xs p-1 font-sans min-w-[200px]">
          <div class="font-semibold text-[#F1F5F6] flex items-center justify-between gap-2 border-b border-[#263238] pb-1.5">
            <span>${spot.name}</span>
            <span class="px-1.5 py-0.5 rounded text-[10px] font-mono-telemetry ${
              isCritical
                ? 'bg-[#E5484D]/15 text-[#E5484D]'
                : isElevated
                ? 'bg-[#F5A623]/15 text-[#F5A623]'
                : 'bg-[#2EB872]/15 text-[#2EB872]'
            }">
              ${(spot.riskScore * 100).toFixed(0)}%
            </span>
          </div>
          <div class="grid grid-cols-2 gap-x-3 gap-y-1 mt-2 text-[11px] text-[#9AAAB2] font-mono-telemetry">
            <div>Slope: <span class="text-[#F1F5F6]">${spot.slope}</span></div>
            <div>Temp: <span class="text-[#F1F5F6]">${spot.temp}</span></div>
            <div>Humidity: <span class="text-[#F1F5F6]">${spot.humidity}</span></div>
            <div>Crew: <span class="text-[#F1F5F6]">${spot.recommendedPersonnel}</span></div>
          </div>
          <div class="mt-2 text-[11px] text-[#9AAAB2] border-t border-[#263238] pt-1.5">
            ${spot.fuelType}
          </div>
        </div>
      `);

      group.addLayer(marker);
    });
  }, [showHotspots, setSelectedDistrict]);

  // Render Simulation Frame Polygons
  useEffect(() => {
    if (!layersRef.current.simulationGroup) return;
    const simGroup = layersRef.current.simulationGroup;
    simGroup.clearLayers();

    if (!showSimOverlay) return;

    if (simulationFrame?.features?.length > 0) {
      simulationFrame.features.forEach((feature) => {
        if (feature.geometry?.coordinates) {
          const coords = feature.geometry.coordinates[0].map((c) => [c[1], c[0]]);

          const poly = L.polygon(coords, {
            color: '#E5484D',
            weight: 2,
            opacity: 0.95,
            fillColor: '#E85D26',
            fillOpacity: 0.52,
          });

          poly.bindPopup(`
            <div class="text-xs font-mono-telemetry p-1">
              <div class="font-semibold text-[#E85D26]">ACTIVE BURN PERIMETER</div>
              <div class="text-[#F1F5F6] mt-0.5">Horizon: T+${currentHour}h</div>
              <div class="text-[#9AAAB2] text-[10px] font-sans">Rothermel CA Isochrone</div>
            </div>
          `);
          simGroup.addLayer(poly);
        }
      });
    } else if (ignitionPoint && currentHour > 0) {
      const radiusKm = Math.max(0.25, currentHour * 0.4);
      const circle = L.circle([ignitionPoint.lat, ignitionPoint.lon], {
        radius: radiusKm * 1000,
        color: '#E5484D',
        weight: 2,
        fillColor: '#E85D26',
        fillOpacity: 0.52,
      });
      simGroup.addLayer(circle);
    }
  }, [simulationFrame, currentHour, showSimOverlay, ignitionPoint]);

  // Pan to selected district
  useEffect(() => {
    if (!selectedDistrict || !mapInstanceRef.current) return;
    if (prevDistrictRef.current === selectedDistrict) return;
    prevDistrictRef.current = selectedDistrict;

    const spot = DISTRICT_HOTSPOTS.find((d) => d.id === selectedDistrict);
    if (spot) {
      mapInstanceRef.current.panTo([spot.lat, spot.lon], { animate: true });
    }
  }, [selectedDistrict]);

  return (
    <section
      className={`relative w-full ${heightClass} rounded-lg overflow-hidden border border-[#263238] bg-[#0E1315]`}
      aria-label="Uttarakhand 100m Wildfire Risk and Spread Map"
    >
      <div
        ref={mapContainerRef}
        style={{ width: '100%', height: '100%', cursor: clickToIgniteMode ? 'crosshair' : 'grab' }}
      />

      {/* Crosshair Targeting Banner */}
      {clickToIgniteMode && (
        <div className="absolute top-3 left-1/2 -translate-x-1/2 z-[400] bg-[#151C1F] border border-[#E5484D] text-[#F1F5F6] px-3.5 py-2 rounded-md text-xs font-medium flex items-center gap-2.5 shadow-lg">
          <Crosshair className="w-4 h-4 text-[#E5484D]" />
          <span>Click anywhere inside Uttarakhand to place ignition origin</span>
          <button
            onClick={() => setClickToIgniteMode(false)}
            className="ml-1 px-2 py-0.5 rounded bg-[#1C2529] hover:bg-[#222D32] text-[#9AAAB2] hover:text-[#F1F5F6] text-[11px] font-mono-telemetry border border-[#263238]"
          >
            ESC
          </button>
        </div>
      )}

      {/* Floating Map Controls */}
      <div className="absolute top-3 right-3 z-[400] flex flex-col gap-2">
        <div className="bg-[#151C1F]/95 backdrop-blur-sm border border-[#263238] rounded-lg p-3 text-xs flex flex-col gap-2.5 min-w-[176px] shadow-lg">
          <div className="flex items-center gap-1.5 border-b border-[#263238] pb-2 text-[#F1F5F6] font-semibold text-xs">
            <Layers className="w-3.5 h-3.5 text-[#9AAAB2]" />
            <span>Map Layers</span>
          </div>

          <div className="grid grid-cols-2 gap-1 bg-[#0E1315] p-0.5 rounded-md border border-[#263238]">
            <button
              onClick={() => {
                sound.click();
                setBaseMapStyle('satellite');
              }}
              className={`px-2 py-1 rounded text-[11px] font-medium transition-colors ${
                baseMapStyle === 'satellite'
                  ? 'bg-[#1C2529] text-[#F1F5F6]'
                  : 'text-[#687982] hover:text-[#F1F5F6]'
              }`}
            >
              Satellite
            </button>
            <button
              onClick={() => {
                sound.click();
                setBaseMapStyle('dark');
              }}
              className={`px-2 py-1 rounded text-[11px] font-medium transition-colors ${
                baseMapStyle === 'dark'
                  ? 'bg-[#1C2529] text-[#F1F5F6]'
                  : 'text-[#687982] hover:text-[#F1F5F6]'
              }`}
            >
              Dark Topo
            </button>
          </div>

          <label className="flex items-center justify-between text-[#9AAAB2] cursor-pointer hover:text-[#F1F5F6] text-xs">
            <span>Spread Isochrone</span>
            <input
              type="checkbox"
              checked={showSimOverlay}
              onChange={(e) => setShowSimOverlay(e.target.checked)}
              className="accent-[#E85D26] w-3.5 h-3.5 rounded"
            />
          </label>

          <label className="flex items-center justify-between text-[#9AAAB2] cursor-pointer hover:text-[#F1F5F6] text-xs">
            <span>Sector Hotspots</span>
            <input
              type="checkbox"
              checked={showHotspots}
              onChange={(e) => setShowHotspots(e.target.checked)}
              className="accent-[#E85D26] w-3.5 h-3.5 rounded"
            />
          </label>
        </div>

        <button
          onClick={() => {
            sound.click();
            if (mapInstanceRef.current) {
              mapInstanceRef.current.setView(MAP_CENTER, DEFAULT_ZOOM);
            }
          }}
          className="px-3 py-1.5 rounded-md bg-[#151C1F]/95 hover:bg-[#1C2529] text-[#9AAAB2] hover:text-[#F1F5F6] text-xs font-medium flex items-center justify-center gap-1.5 border border-[#263238] shadow-lg transition-colors"
        >
          <RotateCcw className="w-3.5 h-3.5" />
          <span>Reset Extent</span>
        </button>
      </div>

      {/* AOI Bounding Coordinates */}
      <div className="absolute bottom-3 left-3 z-[400] bg-[#151C1F]/95 border border-[#263238] rounded-md px-2.5 py-1.5 text-[11px] font-mono-telemetry text-[#9AAAB2] hidden sm:flex items-center gap-2.5 shadow-lg">
        <span className="text-[#F1F5F6] font-medium">AOI</span>
        <span className="text-[#34444C]">|</span>
        <span>29.5°N – 31.5°N</span>
        <span className="text-[#34444C]">|</span>
        <span>77.5°E – 81.0°E</span>
      </div>
    </section>
  );
}
