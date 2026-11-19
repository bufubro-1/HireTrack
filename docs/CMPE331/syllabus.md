# **Tentative Syllabus CMPE 331: Software Engineering Concepts Fall 2026-2027**

|Lecture Time:|Tuesdays|10.00-13.00|CLASSROOM|
|---|---|---|---|
|Recitation Time:|Wednesdays|14.00-16.00|CLASSROOM|



Instructor: Prof.Dr.Tolga Ovatman (tolga.ovatman@bilgi.edu.tr) Office hours (on zoom via appointment): Monday 14.00-16.00

TAs: Yeşim Yiğitbaşı

## **DESCRIPTION**

This course is an introductory level course to the fundamentals of software engineering. One focus of this course is to provide software engineering knowledge and skills that students can put into immediate practical use. Topics covered include requirements engineering, architecting and designing software systems, quality assurance, managing software process, and getting familiar with the state-of-the-art software development tools.

## **TENTATIVE PROGRAM**

**Week 1** Introduction - Software Projects and Software Project Management **Week 2** Software Processes **Week 3** Requirement Specification **Week 4** Requirements Analysis **Week 5** Requirements Analysis and Modeling **Week 6** Software Architecture **Week 7** Software Design Principles **Week 8** Software Design Patterns **Week 9** Software Testing: Unit Testing **Week 10** Software Testing: Non-functional Testing **Week 11-12** Project Demos

## **GRADING POLICY**

**contribution (%)**

|**Midterm**|25|
|---|---|
|**Final**|35|
|**Project**|40|



**At the end of the term students with an average below 40 will get an F.**

## **COURSE PROJECT**

Students are expected to team-up and propose a group project via a project charter. The project should contain at least the following expected technologies:

- Web application that has backend and frontend components, frontend may either be browser, mobile or both.

- Service based design where APIs are offered by the backend components

- Utilization of a structured or NoSQL database (or both)

- Utilization of a cloud service to host the provided services

- Some form of authentication and authorization

- Sustained usage of github technologies, workflows and github projects.

- A considerable amount of Test Driven Development usage: In minimum you should turn in some functional tests together with your requirements specifications.

You are expected to use generative AI heavily throughout the project, some details are as follows:

- You should experiment as much as you can with code assistants such as Claude, Codex, Copilot, etc.

- You are expected to experiment with skills, agents, code generation

   - pipeline/loops/graphs/teams, whatever exists out there.

- At the end of the term you are expected to present your work on your AI pipeline.

- Students will be working in teams and will be free to choose any technology stack they want except they should use Github as code repository and Github Projects for work tracking

Each team is expected to consist of 4-6 students. Teams would be acting in a crossfunctional fashion, there would also be a designated “team contact” who will be responsible from project governance and work tracking. Team contact is expected to contribute in the development of the project as well.

## **PROJECT DELIVERABLES**

You are expected to turn-in your project deliverables via github pull requests (and over learn.bilgi where applicable). Details on deliverables and designated deadlines are as follows:

- Reports: A markdown (MD) file, gathering all of the artifacts defined for each phase. MD file should be in your pull request, also you should transform the MD file to PDF and submit it via learn.bilgi.

- Designs/diagrams: Use PlantUML (preferred) or mermaid format.

- Software Requirements Definition Artifacts

   - Project Plan Documents: WBS, PERT and GANNT diagrams aligned with project milestones in charter.

   - Requirements Definitions: Prepared either as use cases or user stories or some BDD format. Also any use case diagrams if prepared.

   - Functional Tests: Prepare at least one functional test per specification, also prepare some test cases for non-functional tests as well.

   - Requirement Specification Report

- Requirements Analysis Artifacts

   - Data models: A domain model and data model (E-R diagram) should be prepared.

   - Behavioral models: According to the project type, either Business Process Diagrams or Data Flow Models should be generated. There should be enough number of models to cover meaningful execution flows expected to happen in your final software.

   - Requirement Analysis Report

- Software Design Artifacts

   - You should deliver architectural diagrams, representing the architectural components and how they talk via designated interfaces.

   - You should deliver static and dynamic models (class diagrams and sequence diagrams) that document important functionality in your code

   - Introduce important design decisions related to non-functional requirements and explain how you use tools to handle them.

   - Software Design Report

- Software Testing Artifacts

   - Relate your unit test modules with your requirements, explain the code coverage, what kind of metrics did you use.

   - Prepare performance and security tests, briefly explain them and present the results.

   - Run SonarQube analysis, penetration tests and introduce the results, describe how you handle issues identified by these tools

   - Software Testing Report

- Your Code

   - You should use github and add the TA as your team-mate

   - You should use deployment pipelines

   - You should explicitly use a branching and versioning approach

   - You should use pull requests and code reviews.

   - At the end of the project, you should deliver your code over learn.bilgi in zipped file. Your code should not contain any libraries, large images etc. Only the related code, documentation MDs and deployment scripts/definitions should be included.

- Project Presentation

   - Project Walkthrough over selected use cases

   - Project workflow (task flow, repository flow, deployment pipeline, artifact tracability, ai pipeline)

   - Architectural and design decisions

   - Functional / non-functional tests and examples to most serious errors done by AI agent, caught by you.

   - You should perform a smooth presentation.

## **GRADING POLICY**

Project deliverable deadlines and their grade contribution is summarized in the table below. Grade contribution is in absolute points, e.g. 10 point means 10/100 in overall term grade contribution; midterm contribution is 25/100, final contribution is 35/100.

|**Deliverable**|**Deadline**|**Grade Contribution**|
|---|---|---|
|Project Charter|02.10.2026 23:59|Fail if not delivered|
|Requirements Definition Report|11.10.2026 23:59|6|
|Requirement Analysis Report|18.10.2026 23:59|6|
|Software Design Report|15.11.2026 23:59|9|
|Software Testing Report|29.11.2026 23:59|9|
|Codebase|30.11.2026 23:59|Fail if not delivered|
|Presentation|TBA (see sched.)|10|

**Schedule update (19 November 2026):** The Software Testing Report deadline was postponed from `22.11.2026 23:59` to `29.11.2026 23:59` per PM confirmation.



All the grades defined above would be awarded as a team. Your effort would also be graded by the TA and your peers regularly. According to the overall status of your

TA/peer reviews, a scaling factor (0.4 - 1.0) would be applied to your team score to designate your individual score. Peer scoring deadlines are as follows:

- Peer scoring 1: 20.10.2026 23:59

- Peer scoring 2: 24.11.2026 23:59

- Peer scoring 3: 11.12.2026 23:59

Peer scoring would be done over google forms, keep your eye on the learn.bilgi announcements.

## **TURN-IN and LATENESS POLICY**

Project progress reports can **either** be turned in on time or two days late (not both). If turned in late, evaluation will be done over 60/100 points. No assignments or progress demos will be accepted more than 48 hours late for any reason!

**The deadline for the final project code is 30**<sup>**th**</sup> **of November 2026.**

There are also additional milestones indicated in the course schedule.

## **COLLABORATION POLICY**

Project groups may discuss ideas about their projects with other groups, but they should not share any project artifacts with others (e.g., requirement documents, design documents, source code, etc.) Each group is responsible in making sure that their artifacts are well protected from others.

## **MAKE-UP POLICY**

Only the health-related issues approved by the university health center will be subject to a make-up examination as long as the instructor is notified within 48 hours after the exam date.

## **TEXTBOOK**

The following, however, is a list of suggested books:

- Object Oriented and Classical Software Engineering, 8<sup>th</sup> ed., Stephen R. Schach, McGraw Hill, ISBN 978-0-07-337618-9

- Software Engineering, Ian Sommerville, Pearson, ISBN 0-13-394303-8

Additionally, at the end of each week’s presentation you can find related resources.

## **OTHER POLICIES**

For the instructor’s office hours, send an email to the instructor, indicating a couple of available time slots in the office hours, so that the meeting is scheduled beforehand.

The syllabus may also be revised according to the reassessment to be made YÖK. The content to be delivered is certain, but the method of course delivery as well as all other details governing the course are subject to change.
