import React from 'react';
import { Tile, Heading } from '@carbon/react';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend,
} from 'chart.js';
import { Bar } from 'react-chartjs-2';

ChartJS.register(
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend
);

const LOCByTechnologyChart = ({ data = {} }) => {
  // Sample data structure - replace with actual data
  const chartData = {
    labels: data.labels || ['JavaScript', 'Python', 'Java', 'TypeScript', 'C++', 'Go'],
    datasets: [
      {
        label: 'Lines of Code',
        data: data.values || [15000, 12000, 8000, 6000, 4000, 3000],
        backgroundColor: [
          'rgba(255, 99, 132, 0.8)',
          'rgba(54, 162, 235, 0.8)',
          'rgba(255, 206, 86, 0.8)',
          'rgba(75, 192, 192, 0.8)',
          'rgba(153, 102, 255, 0.8)',
          'rgba(255, 159, 64, 0.8)',
        ],
        borderColor: [
          'rgba(255, 99, 132, 1)',
          'rgba(54, 162, 235, 1)',
          'rgba(255, 206, 86, 1)',
          'rgba(75, 192, 192, 1)',
          'rgba(153, 102, 255, 1)',
          'rgba(255, 159, 64, 1)',
        ],
        borderWidth: 1,
      },
    ],
  };

  const options = {
    responsive: true,
    plugins: {
      legend: {
        position: 'top',
      },
      title: {
        display: true,
        text: 'Lines of Code by Technology',
      },
      tooltip: {
        callbacks: {
          label: function(context) {
            return `${context.label}: ${context.parsed.y.toLocaleString()} lines`;
          }
        }
      }
    },
    scales: {
      y: {
        beginAtZero: true,
        ticks: {
          callback: function(value) {
            return value.toLocaleString();
          }
        }
      },
    },
  };

  return (
    <Tile>
      <Heading style={{ marginBottom: '1rem' }}>Lines of Code by Technology</Heading>
      <div style={{ height: '400px' }}>
        <Bar data={chartData} options={options} />
      </div>
    </Tile>
  );
};

export default LOCByTechnologyChart; 