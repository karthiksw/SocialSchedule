import unittest
from unittest.mock import patch, MagicMock
from services.github_service import GitHubService
from requests.auth import HTTPBasicAuth

class TestGitHubService(unittest.TestCase):
    def setUp(self):
        """Set up test fixtures before each test method."""
        self.test_token = "test_token"
        self.test_url = "https://github.ibm.com/api/v3"
        self.github_service = GitHubService(self.test_url, self.test_token)

    @patch('services.github_service.requests.get')
    def test_get_repositories(self, mock_get):
        """Test the get_repositories method"""
        # Mock response data
        mock_response = MagicMock()
        mock_response.json.return_value = [
            {
                'name': 'test-repo',
                'html_url': 'https://github.com/test/test-repo',
                'owner': {'login': 'test-owner'},
                'description': 'Test repository',
                'updated_at': '2024-03-20T12:00:00Z'
            }
        ]
        mock_response.links = {}  # No pagination
        mock_response.raise_for_status = MagicMock()
        mock_get.return_value = mock_response

        # Call the method
        repos = self.github_service.get_repositories()

        # Verify the request was made correctly
        mock_get.assert_called_with(
            'https://api.github.com/user/repos',
            headers={
                'Accept': 'application/vnd.github.v3+json',
                'Authorization': f'token {self.test_token}'
            },
            params={'per_page': 100, 'sort': 'updated', 'direction': 'desc'},
            auth=HTTPBasicAuth('token', self.test_token)
        )

        # Verify the response format
        self.assertEqual(len(repos), 1)
        self.assertEqual(repos[0]['name'], 'test-repo')
        self.assertEqual(repos[0]['url'], 'https://github.com/test/test-repo')
        self.assertEqual(repos[0]['owner'], 'test-owner')
        self.assertEqual(repos[0]['description'], 'Test repository')
        self.assertEqual(repos[0]['updated_at'], '2024-03-20T12:00:00Z')

    @patch('services.github_service.requests.get')
    def test_get_repositories_with_pagination(self, mock_get):
        """Test the get_repositories method with pagination"""
        # Mock first page response
        first_response = MagicMock()
        first_response.json.return_value = [
            {
                'name': 'repo-1',
                'html_url': 'https://github.com/test/repo-1',
                'owner': {'login': 'test-owner'},
                'description': 'First repository',
                'updated_at': '2024-03-20T12:00:00Z'
            }
        ]
        first_response.links = {
            'next': {'url': 'https://api.github.com/user/repos?page=2'}
        }
        first_response.raise_for_status = MagicMock()

        # Mock second page response
        second_response = MagicMock()
        second_response.json.return_value = [
            {
                'name': 'repo-2',
                'html_url': 'https://github.com/test/repo-2',
                'owner': {'login': 'test-owner'},
                'description': 'Second repository',
                'updated_at': '2024-03-20T11:00:00Z'
            }
        ]
        second_response.links = {}  # No more pages
        second_response.raise_for_status = MagicMock()

        # Configure mock to return different responses
        mock_get.side_effect = [first_response, second_response]

        # Call the method
        repos = self.github_service.get_repositories()

        # Verify both pages were fetched
        self.assertEqual(len(repos), 2)
        self.assertEqual(repos[0]['name'], 'repo-1')
        self.assertEqual(repos[1]['name'], 'repo-2')

    @patch('services.github_service.requests.get')
    def test_get_repositories_error_handling(self, mock_get):
        """Test error handling in get_repositories method"""
        # Mock an error response
        mock_get.side_effect = Exception("API Error")

        # Call the method
        repos = self.github_service.get_repositories()

        # Verify error handling
        self.assertEqual(repos, [])

if __name__ == '__main__':
    unittest.main() 