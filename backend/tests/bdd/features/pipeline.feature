@uc04
Feature: Human-controlled recruitment pipeline
  As an authorized recruiter or hiring manager
  I want to manage application state transitions
  So that hiring decisions remain under human control

  @pending_implementation
  Scenario: Authorized recruiter moves an application to Screened
    Given an application exists in Applied state
    And an authenticated recruiter exists
    When the recruiter moves the application to Screened
    Then the transition should succeed
    And the audit record should contain the actor and timestamp

  @pending_implementation
  Scenario: Invalid pipeline transition is rejected
    Given an application exists in Applied state
    When an authorized user requests an invalid state transition
    Then the API response status should be 422

  @pending_implementation
  Scenario: AI service cannot reject an application
    Given an application exists in Technical Interview state
    When an AI service attempts to move the application to Rejected
    Then the API response status should be 403

  @pending_implementation
  Scenario: Unauthorized user cannot issue an offer
    Given an application exists in Technical Interview state
    When an unauthorized user attempts to move it to Offer
    Then the API response status should be 403

  @pending_implementation
  Scenario: Successful transition creates a safe notification
    Given an application exists in Applied state
    When an authorized recruiter moves it to Screened
    Then a notification event should be created
    And the notification should not expose confidential AI details