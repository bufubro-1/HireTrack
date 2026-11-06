Feature: API health monitoring
  As a QA engineer
  I want to verify the API health endpoint
  So that I can confirm the service responds safely

  @automated
  Scenario: Health endpoint responds without exposing secrets
    Given the HireTrack API is available
    When I request the API health status
    Then the health endpoint should return HTTP 200
    And the health response should not expose database credentials
