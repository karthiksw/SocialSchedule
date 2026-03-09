// Simple test script to verify team selection logic
console.log('Testing team selection logic...');

// Mock state
const mockState = {
  selectedTeam: null,
  teams: [
    { id: 1, name: 'team1', created_at: '2024-01-01T00:00:00Z' },
    { id: 2, name: 'team2', created_at: '2024-01-02T00:00:00Z' }
  ]
};

// Test team selection
function testTeamSelection() {
  console.log('Initial state:', mockState);
  
  // Simulate team selection
  const selectedTeam = mockState.teams.find(t => t.id === 1);
  mockState.selectedTeam = selectedTeam;
  
  console.log('After team selection:', mockState);
  
  // Test UI conditions
  const hasSelectedTeam = !!mockState.selectedTeam;
  const opacity = hasSelectedTeam ? 1 : 0.5;
  const cursor = hasSelectedTeam ? 'pointer' : 'not-allowed';
  
  console.log('UI conditions:', {
    hasSelectedTeam,
    opacity,
    cursor,
    teamName: mockState.selectedTeam?.name
  });
  
  return hasSelectedTeam;
}

// Run test
const result = testTeamSelection();
console.log('Test result:', result ? 'PASS' : 'FAIL');

// Test localStorage persistence
function testLocalStorage() {
  const teamId = 1;
  localStorage.setItem('selectedTeamId', teamId.toString());
  
  const savedTeamId = localStorage.getItem('selectedTeamId');
  console.log('localStorage test:', {
    saved: teamId.toString(),
    retrieved: savedTeamId,
    match: teamId.toString() === savedTeamId
  });
}

testLocalStorage(); 