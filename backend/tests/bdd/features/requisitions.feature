@uc01
Feature: Job requisition management
  As a recruiter
  I want to create and publish job requisitions
  So that candidates can apply to published jobs

  @automated
  Scenario: Unauthenticated user cannot create a requisition
    Given the HireTrack API is available
    When an unauthenticated user creates a job requisition
    Then the API response status should be 401

  @automated
  Scenario: Recruiter creates a valid job requisition
    Given an authenticated recruiter exists
    When the recruiter submits valid job requisition details
    Then a draft requisition should be created
    And the response should include the required qualifications

  @automated
  Scenario: Invalid job requisition is rejected
    Given an authenticated recruiter exists
    When the recruiter submits a requisition with a missing title
    Then the API response status should be 422

  @automated
  Scenario: Unauthorized user cannot create a requisition
    Given an authenticated user without recruiter permission exists
    When the user attempts to create a requisition
    Then the API response status should be 403

  @automated
  Scenario: Published requisition becomes publicly visible
    Given a recruiter has created a valid draft requisition
    When the recruiter publishes the requisition
    Then the requisition should appear in the published jobs list

  @automated
  Scenario: Requisition creation and publication persist actor and timestamp
    Given a recruiter has created a valid draft requisition
    When the recruiter publishes the requisition
    Then the stored creation and publication audit records should identify the recruiter
