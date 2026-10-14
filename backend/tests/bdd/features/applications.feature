@uc02
Feature: Candidate application and PDF resume upload
  As a candidate
  I want to apply to a published job
  So that my application can enter the recruitment pipeline

  @pending_implementation
  Scenario: Candidate submits a valid application with a PDF resume
    Given a published job requisition exists
    When a candidate submits valid contact details and a PDF resume
    Then the application should be created in Applied state
    And the PDF should be linked to the application

  @pending_implementation
  Scenario: Candidate cannot apply to an unpublished job
    Given an unpublished job requisition exists
    When a candidate attempts to apply to that job
    Then the application should be rejected with HTTP 422

  @pending_implementation
  Scenario: Non-PDF resume is rejected
    Given a published job requisition exists
    When a candidate uploads a non-PDF resume
    Then the application should be rejected with HTTP 422

  @pending_implementation
  Scenario: Oversized PDF resume is rejected
    Given a published job requisition exists
    When a candidate uploads a PDF exceeding the configured size limit
    Then the application should be rejected with HTTP 422

  @pending_implementation
  Scenario: Resume processing failure preserves the application
    Given an application with an accepted PDF resume exists
    When resume text extraction fails
    Then the application and resume reference should be preserved
    And a processing anomaly should be recorded