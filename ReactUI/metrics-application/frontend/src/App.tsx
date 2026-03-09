import { useState, useEffect } from 'react'
import { Routes, Route } from 'react-router-dom';
import './App.css'
import Layout from './Layout'
import Home from './pages/Home'
import Metrics from './pages/Metrics'
// import Insights from './pages/Insights' // Assuming you have this page

function App() {
  const [teams, setTeams] = useState([])
  const [selectedTeam, setSelectedTeam] = useState(null)

  // Fetch teams and selected team
  const fetchTeamsAndSelected = () => {
    fetch('/api/teams')
      .then(res => res.json())
      .then(data => setTeams(data.teams || []))
    fetch('/api/selected_team')
      .then(res => res.json())
      .then(data => setSelectedTeam(data.selected_team))
  }

  useEffect(() => {
    fetchTeamsAndSelected()
  }, [])

  return (
    <Layout 
      teams={teams}
      selectedTeam={selectedTeam}
      onTeamChange={fetchTeamsAndSelected}
    >
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/metrics" element={<Metrics />} />
        {/* <Route path="/insights" element={<Insights />} /> */}
      </Routes>
    </Layout>
  )
}

export default App
