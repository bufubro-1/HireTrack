@uc02
Feature: Candidate application and PDF resume upload
  As a candidate
  I want to apply to a published job
  So that my application can enter the recruitment pipeline

  @automated
  Scenario: Candidate submits a valid application with a PDF resume
    Given a published job requisition exists
    When a candidate submits valid contact details and a PDF resume
    Then the application should be created in Applied state
    And the PDF should be linked to the application

  @automated
  Scenario: Candidate cannot apply to an unpublished job
    Given an unpublished job requisition exists
    When a candidate attempts to apply to that job
    Then the application should be rejected with HTTP 404

  @automated
  Scenario: Non-PDF resume is rejected
    Given a published job requisition exists
    When a candidate uploads a non-PDF resume
    Then the application should be rejected with HTTP 422

  @automated
  Scenario: Oversized PDF resume is rejected
    Given a published job requisition exists
    When a candidate uploads a PDF exceeding the configured size limit
    Then the application should be rejected with HTTP 422

  @automated
  Scenario: Resume processing failure preserves the application
    Given an application with an accepted PDF resume exists
    When resume text extraction fails
    Then the application and resume reference should be preserved
    And a processing anomaly should be recorded

  @automated
  Scenario: Verified candidate reads only their own minimal application status
    Given a synthetic candidate has requested private status access
    When the candidate exchanges the captured email code
    Then the candidate can read only the contracted own-status fields
    And the email code cannot be exchanged again
    And the candidate token cannot read another application

  @automated
  Scenario: Five incorrect candidate codes prevent status access
    Given a synthetic candidate has requested private status access
    When the candidate submits five incorrect codes
    Then the correct email code no longer grants access
