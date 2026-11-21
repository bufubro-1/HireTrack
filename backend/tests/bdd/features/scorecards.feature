@uc05 @automated
Feature: Interviewer assignment and scorecard management
  As a recruiter
  I want to assign interviewers and collect scorecards
  So that candidate evaluations are recorded securely

  Scenario: Recruiter assigns an interviewer
    Given an application eligible for interview exists
    And an authenticated recruiter exists
    When the recruiter assigns an interviewer to the application
    Then the interviewer assignment should succeed
    And the assignment should be recorded in the audit trail

  Scenario: Assigned interviewer submits a valid scorecard
    Given an interviewer is assigned to an application
    When the interviewer submits a complete scorecard
    Then the scorecard should be saved successfully
    And the scorecard submission should be audited

  Scenario: Unassigned interviewer cannot submit a scorecard
    Given an interviewer is not assigned to an application
    When the interviewer attempts to submit a scorecard
    Then the API response status should be 403
    And the existing scorecard submission endpoint should have been called
    And the denied scorecard operation should leave the application unchanged

  Scenario: Incomplete scorecard is rejected
    Given an interviewer is assigned to an application
    When the interviewer submits a scorecard with missing required fields
    Then the API response status should be 422
    And the existing scorecard submission endpoint should have been called

  Scenario: Unassigned interviewer cannot create a scorecard draft
    Given an interviewer is not assigned to an application
    When the interviewer attempts to create a scorecard draft
    Then the API response status should be 403
    And the denied scorecard operation should leave the application unchanged

  Scenario: Unauthenticated user cannot access scorecards
    Given an application with existing scorecards exists
    When an unauthenticated user requests the scorecards
    Then the API response status should be 401
