@uc03 @automated
Feature: AI-assisted candidate assessment
  As a recruiter
  I want to review advisory AI assessments
  So that I can make informed human decisions

  Scenario: Recruiter views a completed AI assessment
    Given an application with completed AI processing exists
    When an authorized recruiter requests the assessment
    Then the response should include the structured candidate profile
    And the response should include qualification gaps
    And the assessment should be labeled as advisory only
    And the assessment should explain that a human makes the decision

  Scenario: Low-confidence AI assessment has no fit rating
    Given an application with a low-confidence AI assessment exists
    When an authorized recruiter requests the assessment
    Then the assessment processing status should be uncertain
    And the assessment should explain its low confidence
    And the assessment should be labeled as advisory only

  Scenario: Assessment processing is pending
    Given an application with pending AI processing exists
    When an authorized recruiter requests the assessment
    Then the assessment processing status should be pending

  Scenario: Failed AI processing is visible
    Given an application with failed AI processing exists
    When an authorized recruiter requests the assessment
    Then the assessment processing status should be failed
    And a processing anomaly should be visible

  Scenario: AI assessment cannot trigger a hiring decision
    Given an AI assessment has been generated
    When the AI service attempts to reject an application
    Then the action should be denied with HTTP 403

  Scenario: Assessment output does not expose confidential information
    Given an application with completed AI processing exists
    When an authorized recruiter requests the assessment
    Then the response should not expose raw prompts or credentials

  @uc03 @automated
  Scenario: Semantic matching reports unavailable when vector index is not configured
    Given a published requisition exists without a configured semantic matching index
    When an authorized recruiter requests semantic matches for the requisition
    Then semantic matching should report unavailable with reason index_unavailable
    And semantic matching should be advisory only without fabricated matches

  @uc03 @automated
  Scenario: Recruiter views advisory semantic matches separate from fit rating
    Given a published requisition has processed candidate embeddings and a stubbed vector index
    When an authorized recruiter requests semantic matches for the requisition
    Then semantic matching should return ranked advisory matches distinct from fit rating
    And the semantic matching response should not expose raw vectors or candidate contact details

  @uc03 @automated
  Scenario: Failed reanalysis preserves last successful assessment and human pipeline state
    Given an application has a published worker AI assessment ready for reanalysis
    When the recruiter requests reanalysis and the new worker attempt fails
    Then the assessment should report a failed latest run while preserving the last successful result
    And the human pipeline state and candidate notifications should remain unchanged
