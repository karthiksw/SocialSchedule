import React, { useState, useEffect } from 'react';
import { Tile, Heading, Button, ButtonSet } from '@carbon/react';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  PointElement,
  LineElement,
  ArcElement,
  RadarController,
  Title,
  Tooltip,
  Legend,
} from 'chart.js';
import { Bar, Pie, Doughnut, Line, Radar } from 'react-chartjs-2';
import { ChartBar, TableSplit, ChevronDown, ChartPie, ChartLine } from '@carbon/icons-react';

ChartJS.register(
  CategoryScale,
  LinearScale,
  BarElement,
  PointElement,
  LineElement,
  ArcElement,
  RadarController,
  Title,
  Tooltip,
  Legend
);

const COLORS = [
  '#0f62fe', '#28a745', '#ffc107', '#fa4d56', '#6f42c1', '#fd7e14', '#20c997', '#6c757d'
];

const chartTypes = [
  { id: 'pie', label: 'Pie Chart', icon: ChartPie },
  { id: 'bar', label: 'Bar Chart', icon: ChartBar },
  { id: 'doughnut', label: 'Doughnut', icon: null, emoji: '🍩' },
  { id: 'line', label: 'Line Chart', icon: ChartLine },
  { id: 'radar', label: 'Radar Chart', icon: null, emoji: '🕸️' },
];

const chartTypeToComponent = {
  pie: Pie,
  bar: Bar,
  doughnut: Doughnut,
  line: Line,
  radar: Radar,
};

const LOCByTechnologyChart = ({ data = {}, minHeight = 300 }) => {
  const [view, setView] = useState('table'); // 'table' or 'chart'
  const [selectedChartType, setSelectedChartType] = useState('pie');
  const [dropdownOpen, setDropdownOpen] = useState(false);
  const [hasSelectedChartType, setHasSelectedChartType] = useState(false);
  const labels = data.labels || [];
  const values = data.values || [];

  // Reset to Table View and clear chart type selection when data changes
  useEffect(() => {
    setView('table');
    setHasSelectedChartType(false);
    setSelectedChartType('pie');
  }, [JSON.stringify(data)]);

  const chartData = {
    labels,
    datasets: [
      {
        label: 'Lines of Code',
        data: values,
        backgroundColor: COLORS.slice(0, labels.length),
        borderColor: COLORS.slice(0, labels.length),
        borderWidth: selectedChartType === 'line' ? 3 : 1,
        fill: selectedChartType === 'line' ? false : true,
        tension: selectedChartType === 'line' ? 0.4 : 0,
      },
    ],
  };

  const chartOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: selectedChartType === 'bar' ? 'top' : 'bottom',
        display: selectedChartType !== 'bar',
        labels: {
          padding: 8,
          usePointStyle: true,
          font: { size: 9 },
        },
      },
      title: { display: false },
      tooltip: {
        callbacks: {
          label: function(context) {
            const total = values.reduce((a, b) => a + b, 0);
            const val = context.parsed.y || context.parsed;
            const percentage = total ? ((val / total) * 100).toFixed(1) : 0;
            return `${context.label}: ${val.toLocaleString()} lines (${percentage}%)`;
          },
        },
      },
    },
    scales: selectedChartType === 'bar' || selectedChartType === 'line' ? {
      y: {
        beginAtZero: true,
        ticks: {
          callback: function(value) {
            return value.toLocaleString();
          },
        },
      },
      x: selectedChartType === 'bar' ? {
        ticks: { maxRotation: 45, minRotation: 0 },
      } : undefined,
    } : selectedChartType === 'radar' ? {
      r: {
        beginAtZero: true,
        ticks: {
          callback: function(value) {
            return value.toLocaleString();
          },
        },
      },
    } : undefined,
    elements: selectedChartType === 'line' ? {
      point: { radius: 6, hoverRadius: 8 },
    } : undefined,
  };

  const ChartComponent = chartTypeToComponent[selectedChartType];

  return (
    <Tile style={{ minHeight, display: 'flex', flexDirection: 'column', height: '100%', background: '#23272f', color: '#fff', boxShadow: '0 2px 8px rgba(0,0,0,0.08)' }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1rem', flexWrap: 'wrap', gap: '1rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', flex: '1 1 0%' }}>
          <TableSplit size={20} style={{ marginRight: 4, verticalAlign: 'middle' }} />
          <Heading style={{ margin: 0, fontSize: '1.1rem', fontWeight: 600, color: '#fff', letterSpacing: '-0.01em' }}>
            Lines of Code by Technology
          </Heading>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0rem', flex: '0 0 auto' }}>
          <ButtonSet style={{ borderRadius: 4, boxShadow: 'none', padding: 0, margin: 0 }}>
            <Button
              kind={view === 'table' ? 'primary' : 'secondary'}
              size="sm"
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                gap: 4,
                fontWeight: 500,
                fontSize: '0.95rem',
                borderRadius: 4,
                minWidth: 0,
                height: 32,
                padding: 0,
                boxSizing: 'border-box',
              }}
              onClick={() => setView('table')}
              renderIcon={() => <TableSplit size={20} style={{ display: 'block', verticalAlign: 'middle' }} />}
              iconDescription="Table View"
              hasIconOnly={true}
            />
          </ButtonSet>
          <div style={{ position: 'relative' }}>
            <Button
              id="chartDropdownBtn"
              kind="ghost"
              size="sm"
              style={{ display: 'flex', alignItems: 'center', gap: 4, background: '#23272f', color: '#fff', borderRadius: 4, fontWeight: 500, border: '1px solid #393939' }}
              renderIcon={ChevronDown}
              iconDescription="Chart Type"
              onClick={() => { setDropdownOpen(!dropdownOpen); setView('chart'); }}
            >
              {(() => {
                const selected = chartTypes.find(t => t.id === selectedChartType);
                if (selected) {
                  if (selected.icon) {
                    const Icon = selected.icon;
                    return <><Icon size={16} style={{ marginRight: 4 }} />{selected.label}</>;
                  } else if (selected.emoji) {
                    return <><span style={{ fontSize: 16, marginRight: 4 }}>{selected.emoji}</span>{selected.label}</>;
                  }
                }
                return 'Charts';
              })()}
            </Button>
            {dropdownOpen && (
              <div style={{ position: 'absolute', top: '110%', right: 0, zIndex: 10, background: '#23272f', border: '1px solid #393939', borderRadius: 4, boxShadow: '0 2px 8px rgba(0,0,0,0.08)' }}>
                {chartTypes.map(type => {
                  if (type.icon) {
                    const Icon = type.icon;
                    return (
                      <div
                        key={type.id}
                        onClick={() => { setSelectedChartType(type.id); setDropdownOpen(false); setView('chart'); setHasSelectedChartType(true); }}
                        style={{ padding: '0.5em 1em', cursor: 'pointer', background: selectedChartType === type.id ? '#0f62fe' : 'transparent', color: selectedChartType === type.id ? '#fff' : '#fff', fontWeight: selectedChartType === type.id ? 600 : 400, display: 'flex', alignItems: 'center', gap: 8 }}
                      >
                        <Icon size={16} /> {type.label}
                      </div>
                    );
                  } else if (type.emoji) {
                    return (
                      <div
                        key={type.id}
                        onClick={() => { setSelectedChartType(type.id); setDropdownOpen(false); setView('chart'); setHasSelectedChartType(true); }}
                        style={{ padding: '0.5em 1em', cursor: 'pointer', background: selectedChartType === type.id ? '#0f62fe' : 'transparent', color: selectedChartType === type.id ? '#fff' : '#fff', fontWeight: selectedChartType === type.id ? 600 : 400, display: 'flex', alignItems: 'center', gap: 8 }}
                      >
                        <span style={{ fontSize: 16 }}>{type.emoji}</span> {type.label}
                      </div>
                    );
                  }
                  return null;
                })}
              </div>
            )}
          </div>
        </div>
      </div>
      {view === 'table' ? (
        <div className="loc-table-view" style={{ height: '100%', overflowY: 'auto' }}>
          {labels.length === 0 ? (
            <div style={{ color: '#8d8d8d' }}>No data available</div>
          ) : (
            labels.map((tech, idx) => (
              <div key={tech} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem', padding: '0.5rem 0', borderBottom: '1px solid #e0e0e0' }}>
                <span><strong>{tech}</strong></span>
                <span style={{ background: '#0f62fe', color: 'white', borderRadius: '12px', padding: '0.25em 0.75em', fontSize: '0.95em' }}>{values[idx]?.toLocaleString()} lines</span>
              </div>
            ))
          )}
        </div>
      ) : null}
      {view === 'chart' && hasSelectedChartType ? (
        <div className="loc-chart-view" style={{ height: '300px', position: 'relative' }}>
          {ChartComponent && selectedChartType === 'radar' ? (
            (() => {
              try {
                return <ChartComponent data={chartData} options={chartOptions} />;
              } catch (e) {
                return <div style={{ color: 'red', padding: '1rem' }}>Radar chart is not supported for this data.</div>;
              }
            })()
          ) : ChartComponent ? (
            <ChartComponent data={chartData} options={chartOptions} />
          ) : null}
        </div>
      ) : null}
    </Tile>
  );
};

export default LOCByTechnologyChart; 

<style>
{`
.loc-table-view, .loc-chart-view {
  scrollbar-width: thin;
  scrollbar-color: #393939 #23272f;
}
.loc-table-view::-webkit-scrollbar, .loc-chart-view::-webkit-scrollbar {
  width: 8px;
  background: #23272f;
}
.loc-table-view::-webkit-scrollbar-thumb, .loc-chart-view::-webkit-scrollbar-thumb {
  background: #393939;
  border-radius: 4px;
}
.loc-table-view::-webkit-scrollbar-thumb:hover, .loc-chart-view::-webkit-scrollbar-thumb:hover {
  background: #555;
}
`}
</style> 