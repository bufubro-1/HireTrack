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

  @automated
  Scenario: Notification does not expose confidential AI information
    Given a pending status notification with private AI details
    When the status dispatcher sends the notification
    Then the outbound message should contain the candidate's status and application reference
    And the outbound request should exclude private AI and transition details

  @automated
  Scenario: Notification event projection excludes confidential AI information
    Given an authorized human transition has occurred
    When the notification event is recorded
    Then the notification event projection should contain only candidate-safe metadata

  @automated
  Scenario: Failed notification can be retried
    Given a pending status notification from a recruiter transition
    When the provider rejects the first notification attempt with throttling
    Then the same notification should have a retry scheduled after one minute
    And the completed application transition should remain unchanged
    When the dispatcher tries before and at the scheduled retry time
    Then only the due retry should be accepted by the provider
    And the completed application transition should remain unchanged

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
