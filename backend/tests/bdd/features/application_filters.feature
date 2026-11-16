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

  @automated
  Scenario: Unauthenticated user cannot list applications
    Given the HireTrack API is available
    When an unauthenticated user requests the application list
    Then the API response status should be 401

  @automated
  Scenario: Invalid application filter is rejected
    Given an authenticated recruiter exists
    When the recruiter submits an invalid pipeline state filter
    Then the API response status should be 422

  @automated @read_scope
  Scenario: Recruiter reads applications across jobs in the single organization
    Given a recruiter and two applications for distinct existing jobs
    When the scope actor lists applications and reads both details
    Then both applications should be readable by the recruiter

  @automated @read_scope
  Scenario: Interviewer reads assigned resources and cannot read an unassigned resource
    Given an interviewer with one assigned and one unassigned existing application
    When the scope actor lists applications and reads both details
    Then only the assigned application should be readable by the interviewer

  @automated @read_scope
  Scenario: Anonymous and wrong-role actors cannot read existing applications
    Given a recruiter and two applications for distinct existing jobs
    When anonymous and wrong-role actors request the list and an existing detail
    Then anonymous reads should return 401 and wrong-role reads should return 403

  @pending_implementation @pagination_contract
  Scenario: Recruiter follows combined filters across every page and clears them
    Given a recruiter has more than twenty matching applications across several jobs
    When the recruiter follows all filtered pages and then clears the filters
    Then every matching application should appear exactly once with active filters
    And clearing the filters should start a fresh unfiltered first page

  @pending_implementation @pagination_contract
  Scenario: Interviewer scope is applied before pagination
    Given an interviewer has assigned applications after earlier unassigned records
    When the interviewer follows every two-item application page
    Then every assigned application and no unassigned application should be returned

  @pending_implementation @pagination_contract
  Scenario: Administrator audit includes only the returned application pages
    Given an administrator can read more applications than fit in two pages
    When the administrator reads the first two seven-item application pages
    Then only applications returned on those pages should have one read audit record
