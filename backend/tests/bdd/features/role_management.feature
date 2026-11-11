@uc07 @automated
Feature: User role management
  As an administrator
  I want to manage user roles
  So that system permissions remain secure

  Scenario: Admin assigns a valid role to a user
    Given an authenticated administrator exists
    And a target user exists
    When the administrator assigns a valid role to the user
    Then the user's role should be updated
    And the role change should be recorded in the audit trail

  Scenario: Non-admin user cannot assign roles
    Given an authenticated non-admin user exists
    And a target user exists
    When the non-admin user attempts to assign a role
    Then the API response status should be 403

  Scenario: Assigning a role to a nonexistent user is rejected
    Given an authenticated administrator exists
    When the administrator assigns a role to a nonexistent user
    Then the API response status should be 404

  Scenario: Invalid role assignment is rejected
    Given an authenticated administrator exists
    And a target user exists
    When the administrator submits an invalid role assignment
    Then the API response status should be 422

  Scenario: Unauthenticated user cannot modify roles
    Given the HireTrack API is available
    When an unauthenticated user attempts to assign a role
    Then the API response status should be 401
