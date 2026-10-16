@uc06
Feature: Application filtering and access control
  As an authorized recruiter
  I want to filter applications by job and pipeline state
  So that I can review relevant candidates securely

  @pending_implementation
  Scenario: Recruiter filters applications by job
    Given an authenticated recruiter exists
    And applications for multiple jobs exist
    When the recruiter filters applications by job
    Then only applications for the selected job should be returned

  @pending_implementation
  Scenario: Recruiter filters applications by pipeline state
    Given an authenticated recruiter exists
    And applications in different pipeline states exist
    When the recruiter filters applications by Screened state
    Then only Screened applications should be returned

  @pending_implementation
  Scenario: Unauthenticated user cannot list applications
    Given the HireTrack API is available
    When an unauthenticated user requests the application list
    Then the API response status should be 401

  @pending_implementation
  Scenario: Invalid application filter is rejected
    Given an authenticated recruiter exists
    When the recruiter submits an invalid pipeline state filter
    Then the API response status should be 422

  @pending_implementation
  Scenario: Recruiter cannot access applications outside authorized scope
    Given a recruiter has access to a limited set of jobs
    When the recruiter requests applications outside that scope
    Then the request should be denied or return no unauthorized records