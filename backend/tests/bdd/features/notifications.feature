@uc08
Feature: Candidate-safe recruitment notifications
  As a recruitment system
  I want to notify candidates about authorized status changes
  So that candidates receive accurate and safe updates

  @automated
  Scenario: Human-approved transition triggers a notification
    Given an application exists in Applied state
    And an authenticated recruiter exists
    When the recruiter moves the application to Screened
    Then a candidate notification should be created
    And the notification should reference the updated application status

  @pending_implementation
  Scenario: Notification does not expose confidential AI information
    Given a candidate notification is ready to be sent
    When the notification content is generated
    Then the notification should not contain raw AI prompts
    And the notification should not expose internal AI rationale

  @automated
  Scenario: Notification event projection excludes confidential AI information
    Given an authorized human transition has occurred
    When the notification event is recorded
    Then the notification event projection should contain only candidate-safe metadata

  @pending_implementation
  Scenario: Failed notification can be retried
    Given a candidate notification is pending
    When the notification delivery fails
    Then the notification should be marked for retry
    And the application status should remain unchanged

  @automated
  Scenario: Unauthorized transition does not trigger a notification
    Given an application exists in Applied state
    When an unauthorized user attempts to change the application status
    Then the API response status should be 403
    And no candidate notification should be created

  @automated
  Scenario: Notification event is traceable
    Given an authorized human transition has occurred
    When the notification event is recorded
    Then the notification should reference the application
    And the notification event should be traceable
