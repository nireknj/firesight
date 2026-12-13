import React, { useState, useEffect, useCallback } from 'react';
import axios from 'axios';
import SidebarNav from './components/SidebarNav';
import LiveOperationsView from './components/LiveOperationsView';
import MapView from './components/MapView';
import SimulationController from './components/SimulationController';
import WeatherControls from './components/WeatherControls';
import ExplainabilityView from './components/ExplainabilityView';
import ResourceDispatchView from './components/ResourceDispatchView';
import ModelTelemetryView from './components/ModelTelemetryView';
import EmergencyAlertModal from './components/EmergencyAlertModal';
import { sound } from './utils/sound';

const API_BASE = '/api';

export default function App() {
  const [activeTab, setActiveTab] = useState('operations');
  const [soundEnabled, setSoundEnabled] = useState(true);
  const [alertModalOpen, setAlertModalOpen] = useState(false);
  const [selectedDistrict, setSelectedDistrict] = useState('pauri');
  const [clickToIgniteMode, setClickToIgniteMode] = useState(false);
  const [apiStatus, setApiStatus] = useState('local'); // 'connected' | 'local'

  // Simulation & Map State
  const [ignitionPoint, setIgnitionPoint] = useState({ lat: 29.8688, lon: 78.8383 });
  const [currentHour, setCurrentHour] = useState(0);
  const [maxHour] = useState(12);
  const [simRunning, setSimRunning] = useState(false);
  const [playbackSpeed, setPlaybackSpeed] = useState(1);
  const [isSimulating, setIsSimulating] = useState(false);
  const [simulationFrame, setSimulationFrame] = useState(null);
  const [cachedFrames, setCachedFrames] = useState({});
  const [burnedData, setBurnedData] = useState([]);

  // Environmental Parameters
  const [weatherParams, setWeatherParams] = useState({
    windSpeed: 5.0,
    windDirection: 180.0,
    temperature: 35.0,
    humidity: 30,
  });

  // Check backend API health on mount
  useEffect(() => {
    let active = true;
    axios
      .get(`${API_BASE}/health`, { timeout: 2500 })
      .then((res) => {
        if (active && res?.data?.status === 'healthy') {
          setApiStatus('connected');
        }
      })
      .catch(() => {
        if (active) setApiStatus('local');
      });
    return () => {
      active = false;
    };
  }, []);

  // Generate geometric elliptical isochrone frame
  const generateIsochroneForHour = useCallback(
    (hour, point = ignitionPoint, weather = weatherParams) => {
      if (!point) return null;
      const { lat, lon } = point;
      const points = [];
      const count = 36;
      const baseRadius = 0.003 + hour * 0.0055 * (1 + weather.windSpeed / 15);
      const windRad = ((weather.windDirection + 180) * Math.PI) / 180;

      for (let i = 0; i < count; i++) {
        const angle = (i / count) * 2 * Math.PI;
        const r = baseRadius * (1 + 0.6 * Math.cos(angle - windRad));
        const ptLat = lat + r * Math.sin(angle);
        const ptLon = lon + r * 1.15 * Math.cos(angle);
        points.push([ptLon, ptLat]);
      }
      points.push(points[0]);

      return {
        type: 'FeatureCollection',
        features: [
          {
            type: 'Feature',
            geometry: {
              type: 'Polygon',
              coordinates: [points],
            },
            properties: {
              hour,
              fire_state: 'burning',
            },
          },
        ],
      };
    },
    [ignitionPoint, weatherParams]
  );

  // Load simulation frame for a given hour
  const loadSimulationFrame = useCallback(
    async (hour) => {
      if (cachedFrames[hour]) {
        setSimulationFrame(cachedFrames[hour]);
        return;
      }

      try {
        const res = await axios.get(`${API_BASE}/simulation/frame/${hour}`);
        if (res?.data?.features?.length > 0) {
          setSimulationFrame(res.data);
          return;
        }
      } catch {
        // Fallback to dynamic geometric calculation
      }

      const fallbackGeoJSON = generateIsochroneForHour(hour);
      if (fallbackGeoJSON) {
        setSimulationFrame(fallbackGeoJSON);
      }
    },
    [cachedFrames, generateIsochroneForHour]
  );

  useEffect(() => {
    loadSimulationFrame(currentHour);
  }, [currentHour, loadSimulationFrame]);

  // Trigger custom Rothermel CA simulation
  const handleRunSimulation = async (targetPoint = ignitionPoint, startPlayback = true) => {
    setIsSimulating(true);
    const pt = targetPoint || ignitionPoint;

    const localFrames = {};
    const localBurnedData = [];

    for (let h = 0; h <= maxHour; h++) {
      localFrames[h] = generateIsochroneForHour(h, pt, weatherParams);
      localBurnedData.push({
        hour: h,
        burned_km2: +(Math.pow(h + 1, 2.1) * 0.08 * (1 + weatherParams.windSpeed / 12)).toFixed(2),
        burned_cells: Math.round(Math.pow(h + 1, 2.1) * 8),
      });
    }

    setCachedFrames(localFrames);
    setBurnedData(localBurnedData);
    setSimulationFrame(localFrames[0]);
    setCurrentHour(0);

    try {
      const payload = {
        ignition_lat: pt.lat,
        ignition_lon: pt.lon,
        duration_hours: maxHour,
        wind_speed: weatherParams.windSpeed,
        wind_direction: weatherParams.windDirection,
        humidity: weatherParams.humidity / 100.0,
        temperature: weatherParams.temperature,
      };

      const res = await axios.post(`${API_BASE}/simulate`, payload).catch(() => null);

      if (res?.data) {
        setApiStatus('connected');
        const simRes = res.data;
        if (simRes.hourly_geojson?.length > 0) {
          const apiFrames = {};
          simRes.hourly_geojson.forEach((gj, idx) => {
            apiFrames[idx] = gj;
          });
          setCachedFrames(apiFrames);
          setSimulationFrame(apiFrames[0]);
        }

        if (simRes.burned_km2_by_hour) {
          const newBurnedData = simRes.burned_km2_by_hour.map((km2, idx) => ({
            hour: idx,
            burned_km2: km2,
            burned_cells: simRes.burned_cells_by_hour ? simRes.burned_cells_by_hour[idx] : idx * 10,
          }));
          setBurnedData(newBurnedData);
        }
      }
    } catch {
      // Fallback already populated
    } finally {
      setIsSimulating(false);
      if (startPlayback) setSimRunning(true);
    }
  };

  const handleIgnitionTrigger = (newPoint) => {
    setIgnitionPoint(newPoint);
    handleRunSimulation(newPoint, true);
  };

  useEffect(() => {
    handleRunSimulation(ignitionPoint, false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="min-h-screen bg-[#0E1315] text-[#F1F5F6] flex flex-col lg:flex-row">
      <SidebarNav
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        soundEnabled={soundEnabled}
        setSoundEnabled={setSoundEnabled}
        activeAlertsCount={3}
        onTriggerAlertModal={() => setAlertModalOpen(true)}
        apiStatus={apiStatus}
      />

      <main className="flex-1 min-w-0 flex flex-col">
        {activeTab === 'operations' && (
          <LiveOperationsView
            simulationFrame={simulationFrame}
            currentHour={currentHour}
            setCurrentHour={setCurrentHour}
            maxHour={maxHour}
            simRunning={simRunning}
            setSimRunning={setSimRunning}
            playbackSpeed={playbackSpeed}
            setPlaybackSpeed={setPlaybackSpeed}
            burnedData={burnedData}
            ignitionPoint={ignitionPoint}
            setIgnitionPoint={setIgnitionPoint}
            clickToIgniteMode={clickToIgniteMode}
            setClickToIgniteMode={setClickToIgniteMode}
            selectedDistrict={selectedDistrict}
            setSelectedDistrict={setSelectedDistrict}
            onIgnitionTrigger={handleIgnitionTrigger}
            weatherParams={weatherParams}
            onNavigateTab={(tab) => {
              sound.select();
              setActiveTab(tab);
            }}
          />
        )}

        {activeTab === 'simulation' && (
          <div className="p-4 lg:p-6 max-w-[1480px] w-full mx-auto space-y-5">
            <header className="flex flex-wrap items-end justify-between gap-4 border-b border-[#263238] pb-4">
              <div>
                <h1 className="text-lg font-bold tracking-tight text-[#F1F5F6]">
                  Rothermel Cellular Automata Simulator
                </h1>
                <p className="text-xs text-[#9AAAB2] mt-0.5">
                  Couple wind velocity, heading, temperature, and relative humidity to project 12-hour fire perimeters.
                </p>
              </div>
              <div className="flex items-center gap-2 text-xs font-mono-telemetry bg-[#151C1F] border border-[#263238] px-3 py-1.5 rounded-md">
                <span className="text-[#687982]">ORIGIN</span>
                <span className="text-[#F1F5F6]">
                  {ignitionPoint.lat}°N, {ignitionPoint.lon}°E
                </span>
              </div>
            </header>

            <MapView
              simulationFrame={simulationFrame}
              currentHour={currentHour}
              ignitionPoint={ignitionPoint}
              setIgnitionPoint={setIgnitionPoint}
              clickToIgniteMode={clickToIgniteMode}
              setClickToIgniteMode={setClickToIgniteMode}
              selectedDistrict={selectedDistrict}
              setSelectedDistrict={setSelectedDistrict}
              onIgnitionTrigger={handleIgnitionTrigger}
              heightClass="h-[440px] lg:h-[480px]"
            />

            <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
              <div className="xl:col-span-7">
                <SimulationController
                  currentHour={currentHour}
                  setCurrentHour={setCurrentHour}
                  maxHour={maxHour}
                  simRunning={simRunning}
                  setSimRunning={setSimRunning}
                  playbackSpeed={playbackSpeed}
                  setPlaybackSpeed={setPlaybackSpeed}
                  burnedData={burnedData}
                  showChart
                />
              </div>
              <div className="xl:col-span-5">
                <WeatherControls
                  weatherParams={weatherParams}
                  setWeatherParams={setWeatherParams}
                  onRunSimulation={() => handleRunSimulation(ignitionPoint, true)}
                  isSimulating={isSimulating}
                />
              </div>
            </div>
          </div>
        )}

        {activeTab === 'explainability' && (
          <div className="p-4 lg:p-6 max-w-[1480px] w-full mx-auto">
            <ExplainabilityView
              selectedDistrict={selectedDistrict}
              setSelectedDistrict={setSelectedDistrict}
            />
          </div>
        )}

        {activeTab === 'dispatch' && (
          <div className="p-4 lg:p-6 max-w-[1480px] w-full mx-auto">
            <ResourceDispatchView />
          </div>
        )}

        {activeTab === 'telemetry' && (
          <div className="p-4 lg:p-6 max-w-[1480px] w-full mx-auto">
            <ModelTelemetryView />
          </div>
        )}
      </main>

      <EmergencyAlertModal
        isOpen={alertModalOpen}
        onClose={() => setAlertModalOpen(false)}
        onSelectDistrict={(id) => {
          setSelectedDistrict(id);
          setActiveTab('operations');
        }}
      />
    </div>
  );
}
