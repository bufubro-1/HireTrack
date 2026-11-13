@automated @workflow_api
Feature: Human workflow and safe feedback
  Scenario: A human transition records one safe notification event
    Given a published job requisition exists
    When a recruiter screens a submitted application
    Then one pending notification should exist without the private decision reason

  Scenario: An assigned interviewer cannot overwrite a submitted scorecard
    Given a published job requisition exists
    When an assigned interviewer submits the same scorecard twice
    Then the first scorecard should be preserved without an automatic pipeline change

  Scenario: Missing assessment evidence remains visibly pending
    Given a published job requisition exists
    When a recruiter reads an application without an assessment
    Then the assessment should be pending and advisory without a fabricated rating
