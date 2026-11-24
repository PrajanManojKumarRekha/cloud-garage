# Garage

![Garage Project Icon](assets/garage-icon.png)

> **A diagnostic garage for your cloud systems.**

## Table of Contents

- [Description](#markdown-header-description)
- [General Info](#markdown-header-general-info)
- [Technologies Used](#markdown-header-technologies-used)
- [Features](#markdown-header-features)

## Description

### Who are we working with?

We are **Team Jawa**, a group of Software Engineering students at **Texas State University** studying under **Dr. Ted Lehr**.

Our team consists of:

- Mohit Ghimire
- Trey Rachall
- Kripa Paudel
- Prajan Manoj Kumar Rekha
- Komal Adhikari
- Himson Chapagain



### What are we creating?

We are creating **Garage**, a diagnostic platform that helps developers identify and understand bottlenecks in distributed and microservice-based applications.

The idea behind the name is similar to a mechanic's garage. A mechanic diagnoses problems in a vehicle, determines what is preventing it from performing properly, and recommends what should be fixed. Garage applies that same concept to cloud and distributed systems.

### Who are we creating it for?

Garage is primarily being created for developers and engineering teams that build or maintain distributed, cloud-based, and microservice-oriented applications.

It is intended for developers who need to answer questions such as:

- What is making my application slow?
- Which service is limiting scalability?
- How is one overloaded or failing service affecting the rest of the system?
- Which bottlenecks should I address first?
- Where might cloud resources be used inefficiently?

Although developers are the direct users of Garage, improving the systems they maintain can also lead to faster and more reliable experiences for their end users.

### Why are we creating it?

Diagnosing problems in distributed systems can require developers to investigate multiple services, dependencies, configurations, and infrastructure components before locating the actual cause of a problem.

Garage is intended to make that process faster and easier by helping developers identify the most important bottlenecks.

By doing so, Garage aims to:

- Increase developer productivity
- Reduce time spent diagnosing distributed-system problems
- Improve application scalability
- Reduce unnecessary cloud-resource usage and cost
- Help developers understand system-wide effects of individual service failures
- Improve application performance and reliability
- Provide a better experience for the users of those applications



### Vision Statement

> **Team Jawa is building Garage, a diagnostic platform for distributed and cloud-based systems that helps developers identify bottlenecks, understand their system-wide effects, and make informed improvements so they can build faster, more scalable, and more reliable applications.**



## General Info

Garage follows the theme of a mechanic's garage, except instead of diagnosing problems with vehicles, Garage is designed to help diagnose problems within cloud and distributed software systems.

The project will be developed incrementally throughout the semester. The team has discussed beginning with clearly separated components that can later be separated into independent microservices when individual components need to be deployed, containerized, or scaled independently.

**Project Icon:**  
The project icon follows the Garage theme and represents the idea of diagnosing or repairing cloud systems.

## Technologies Used

The following technologies represent the team’s current technology decisions and planned stack. These choices may continue to evolve as the project develops.

### Frontend

- **Angular** — Frontend framework
- **TypeScript** — Frontend programming language
- **NgRx** — State management for the Angular frontend

The Angular application lives in `frontend/garage-web`. See its README for
local setup commands and frontend architecture rules.

### Backend

- **Python** — Backend development, particularly for functionality involving LLMs
- **Java** — Backend service development
- **Spring Boot** — Framework for Java-based backend services
- **REST APIs** — Communication between different parts of the system

Different backend components may use different languages when appropriate because the system is being designed with separated service boundaries.

### Databases

- **PostgreSQL** — Structured information such as users, projects, and project metadata
- **MongoDB** — Flexible or semi-structured application and project information
- **MongoDB Atlas Vector Search** — Vector-based storage and retrieval used for AI-related context and retrieval



### Cloud and Deployment

- **Microsoft Azure** — Cloud provider
- **Kubernetes** — Container orchestration
- **Minikube** — Local Kubernetes development and testing



### Authentication

- **Auth0** — Authentication service
- **OAuth** — Authentication and authorization flow used by the application



### AI and LLM Technologies

- **Gemini** — LLM provider
- **Grok** — Alternative LLM provider
- **OpenAI** — Alternative LLM provider
- **LiteLLM** — Used to provide a common interface and route between different LLM providers

The team has discussed using multiple LLM providers so that another provider can be used when the primary provider is unavailable or reaches its request limits.

### External Services and Development Tools

- **GitHub API** — Planned for retrieving information from connected software repositories
- **Git** — Version control
- **Bitbucket** — Team source-code repository
- **Jira** — Project and sprint management



## Features

The following features reflect the team's current planned functionality for Garage. Some will be implemented in Sprint 1, while others may be completed in later sprints.

### 1. Create Project

**User Story:**  
As a developer, I would like to create a project in Garage so that I can store information about the application I want to analyze.

**What it does:**  
Allows a user to create a new project inside Garage. A project represents the software or distributed system that the user wants Garage to eventually analyze. The project provides a central place for information and future diagnoses related to that system.

**Who or what uses it:**  
Developers using Garage create and access projects for the software systems they want to analyze.

### 2. Initial Frontend Interface

**User Story:**
As a developer, I would like to use a web interface for Garage so that I can create, view, and navigate my projects without interacting with the backend directly.

**What it does:**  
Establishes the initial Angular frontend for Garage and provides the user interface needed to begin interacting with the application. The first version will support the basic interface needed for functionality such as creating and accessing projects.

**Who or what uses it:**  
Developers interact with Garage through this frontend interface.

### 3. Project Service

**User Story:**
As a developer, I would like a dedicated backend service to manage project data so that my project details, configurations, and diagnosis history are stored securely and handled independently from other system components.

**What it does:**
Creates the backend component responsible for handling project information. It provides the foundation for creating, storing, and retrieving the information associated with a Garage project.

**Who or what uses it:**
The Garage application uses the Project Service whenever project information needs to be created, retrieved, or managed.

### 4. Portal / API Gateway

**User Story:**
As a frontend client, I would like a central API gateway so that all of my requests can be securely and efficiently routed to the correct backend microservices through a single entry point.

**What it does:**
Creates the main entry point between the Garage frontend and its backend components. It provides a central location through which requests from the frontend can be routed to the appropriate backend functionality.

**Who or what uses it:**
The Garage frontend communicates with backend components through the Portal / API Gateway.
Let me know if you need to tweak the wording on these, or if you want to start planning out the endpoints and routes for that gateway next!

### 5. Bottleneck Diagnosis Service

**User Story:**
As a developer, I would like to run a bottleneck diagnosis on one of my projects so that I can identify potential performance or scalability issues.

**What it does:**  
Analyzes a selected Garage project to identify possible bottlenecks and generate findings or recommendations. The service can gather project information, prepare context for an LLM, process the response, and store the resulting diagnosis.

**Who or what uses it:**  
Users use the Bottleneck Diagnosis Service when they want Garage to analyze a project and provide insight into possible performance, scalability, or system-design problems.

### 6. Bottleneck Evidence

**User Story:**

As a developer, I would like to view the evidence behind an identified
bottleneck so that I can understand why the system considers a particular
service to be causing a performance issue.

**What it does:**

Displays the performance information used to support a bottleneck diagnosis,
such as response times and waiting times. This helps developers understand
why a service was identified as a possible bottleneck.

**Who or what uses it:**

Developers use this feature when reviewing the results of a bottleneck
diagnosis.

### 7. Diagnosis History

**User Story:**

As a developer, I would like to view previous bottleneck diagnoses for my
project so that I can track past performance issues.

**What it does:**

Stores and displays previous diagnoses for a project. Users can view past
diagnosis results and when each diagnosis was performed.

**Who or what uses it:**

Developers use this feature to review previous diagnoses for their projects.

### 8. User Service

**User Story:**

As a developer, I would like Garage to store my profile information and preferences so that my projects and diagnoses are linked to my account and the application is set up the way I prefer each time I log in.

**What it does:**

Creates the backend component that manages application-specific user information. Auth0 handles login and identity, while the User Service stores details such as the user's name, organization, role, and preferences, and links each user to their Auth0 identity. This lets Garage associate projects and diagnoses with the user who created or requested them. A cache can be added later if user information is accessed frequently.

**Who or what uses it:**

Developers rely on the User Service indirectly whenever they log in, view or update their settings, or access their own projects. The Portal / API Gateway, Project Service, and Bottleneck Diagnosis Service use it when they need to identify the current user or check their role.

### 9. User Authentication

**User Story:**

As a developer, I would like to securely sign in to Garage so that I can access only my own projects and diagnosis information.

**What it does:**

Allows users to register, log in, and securely access Garage using Auth0 and OAuth. The feature protects project data by ensuring that only authorized users can create, view, update, or manage their own projects and diagnoses.

**Who or what uses it:**

Developers use authentication when accessing Garage and managing their project information.

### 10. GitHub Repository Integration

**User Story:**

As a developer, I would like to connect my GitHub repository to a Garage project so that Garage can use my application’s code and repository information during bottleneck diagnosis.

**What it does:**

Allows a user to link a GitHub repository to a Garage project through the GitHub API. Garage can retrieve relevant repository information, such as project structure and code context, to support more informed diagnostics and recommendations.

**Who or what uses it:**

Developers use this feature when they want Garage to analyze information from a repository connected to one of their projects.

# Sprint 1 🏃 (Sep 21st - Oct 2nd)

Sprint 1 focused on laying the foundation for the application architecture, including:

- Building the initial frontend interface
- Creating the API Gateway with basic authentication and routing
- Establishing the Project Service foundation
- Implementing basic project CRUD functionality

![Sprint 1](assets/sprint-1.png)

# Contributions

## Trey: “Developed the initial Project Service with a basic API for creating and managing projects within the application.”

### Jira Task [SCRUM-60](https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-60): Initialize Project Service Repository and Scaffold Framework

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-60](https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-60)
- Commit Link: [85b2f55](https://bitbucket.org/cs3398-jawa-f26/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/commits/85b2f5595dc7d22eeb255d01b994ce827eb02054)

### Jira Task [SCRUM-62](https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-62): Implement CRUD REST Endpoints for Project Management

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-62](https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-62)
- Pull Request Link: [https://bitbucket.org/%7Be2ed853e-522c-4353-a777-1ae63bb4bd07%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/pull-requests/2](https://bitbucket.org/%7Be2ed853e-522c-4353-a777-1ae63bb4bd07%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/pull-requests/2)

### Jira Task [SCRUM-63](https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-63): Implement Data Validation and Error Handling

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-63](https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-63)
- Commit Link: [9392cf8](https://bitbucket.org/cs3398-jawa-f26/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/commits/9392cf8116fcdc31d748af15c5b055312fba113e)

### Jira Task [SCRUM-64](https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-64): Write Unit and Integration Tests for Project Service

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-64](https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-64)
- Pull Request Link: [https://bitbucket.org/%7Be2ed853e-522c-4353-a777-1ae63bb4bd07%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/pull-requests/14](https://bitbucket.org/%7Be2ed853e-522c-4353-a777-1ae63bb4bd07%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/pull-requests/14)

### Jira Task [SCRUM-80](https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-80): Add detailed error logging and specific global exception for missing x-user-id header

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-80](https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-80)
- Pull Request Link: [https://bitbucket.org/%7Be2ed853e-522c-4353-a777-1ae63bb4bd07%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/pull-requests/18](https://bitbucket.org/%7Be2ed853e-522c-4353-a777-1ae63bb4bd07%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/pull-requests/18)

## Komal: “Set up the Angular frontend, configured NgRx state management, implemented the application layout and routing, and developed authentication and security middleware.”

### Jira Task [SCRUM-66](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-66?atlOrigin=eyJpIjoiYjFhOWM1NjRiNTIwNGM5Mzk5MWNiODNhZDVlMjA4MGYiLCJwIjoiaiJ9): Setup Angular Application

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-66?atlOrigin=eyJpIjoiYjFhOWM1NjRiNTIwNGM5Mzk5MWNiODNhZDVlMjA4MGYiLCJwIjoiaiJ9](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-66?atlOrigin=eyJpIjoiYjFhOWM1NjRiNTIwNGM5Mzk5MWNiODNhZDVlMjA4MGYiLCJwIjoiaiJ9)
- Branch Link: [https://bitbucket.org/cs3398-jawa-f26/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/branch/feature/SCRUM-66-setup-angular-application](https://bitbucket.org/cs3398-jawa-f26/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/branch/feature/SCRUM-66-setup-angular-application)

### Jira Task [SCRUM-77](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-77?atlOrigin=eyJpIjoiZTdkMGIxMjg4OTY0NGQxMDhkOWRkNjYwN2NhZGU3MWQiLCJwIjoiaiJ9): Research About NgRx State Management Tool

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-77?atlOrigin=eyJpIjoiZTdkMGIxMjg4OTY0NGQxMDhkOWRkNjYwN2NhZGU3MWQiLCJwIjoiaiJ9](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-77?atlOrigin=eyJpIjoiZTdkMGIxMjg4OTY0NGQxMDhkOWRkNjYwN2NhZGU3MWQiLCJwIjoiaiJ9)
- Pull Request Link: No Pull Request

### Jira Task [SCRUM-68](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-68?atlOrigin=eyJpIjoiYmJmN2I1Y2JlN2VlNDI2NDlhYTJlMWVjZjFiYjUyYzQiLCJwIjoiaiJ9): Configure NgRx State Management for Projects

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-68?atlOrigin=eyJpIjoiYmJmN2I1Y2JlN2VlNDI2NDlhYTJlMWVjZjFiYjUyYzQiLCJwIjoiaiJ9](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-68?atlOrigin=eyJpIjoiYmJmN2I1Y2JlN2VlNDI2NDlhYTJlMWVjZjFiYjUyYzQiLCJwIjoiaiJ9)
- Pull Request Link: [https://bitbucket.org/%7Be2ed853e-522c-4353-a777-1ae63bb4bd07%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/pull-requests/3](https://bitbucket.org/%7Be2ed853e-522c-4353-a777-1ae63bb4bd07%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/pull-requests/3)

### Jira Task [SCRUM-67](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-67?atlOrigin=eyJpIjoiMzE0YjQ3MTdlNjI0NDkxZjgxOWRjN2YxZTE2MDcwYzciLCJwIjoiaiJ9): Implement the Application Layout, Navigation, and Routing

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-67?atlOrigin=eyJpIjoiMzE0YjQ3MTdlNjI0NDkxZjgxOWRjN2YxZTE2MDcwYzciLCJwIjoiaiJ9](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-67?atlOrigin=eyJpIjoiMzE0YjQ3MTdlNjI0NDkxZjgxOWRjN2YxZTE2MDcwYzciLCJwIjoiaiJ9)
- Pull Request Link: [https://bitbucket.org/%7Be2ed853e-522c-4353-a777-1ae63bb4bd07%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/pull-requests/8](https://bitbucket.org/%7Be2ed853e-522c-4353-a777-1ae63bb4bd07%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/pull-requests/8)

### Jira Task [SCRUM-78](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-78?atlOrigin=eyJpIjoiOGZkZmUzNmMwYzYxNDJmYTgwNmZhNzI0MjMxM2E2MDEiLCJwIjoiaiJ9): Study About Authentication and Rate Limiting

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-78?atlOrigin=eyJpIjoiOGZkZmUzNmMwYzYxNDJmYTgwNmZhNzI0MjMxM2E2MDEiLCJwIjoiaiJ9](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-78?atlOrigin=eyJpIjoiOGZkZmUzNmMwYzYxNDJmYTgwNmZhNzI0MjMxM2E2MDEiLCJwIjoiaiJ9)
- Pull Request Link: No Pull Request

### Jira Task [SCRUM-27](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-56?atlOrigin=eyJpIjoiYzE1OTYxNGIxYTNiNGFjOTlhYzI4ZWU4NWUwZDAyZjUiLCJwIjoiaiJ9): Develop Authentication and Security Middleware

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-56?atlOrigin=eyJpIjoiYzE1OTYxNGIxYTNiNGFjOTlhYzI4ZWU4NWUwZDAyZjUiLCJwIjoiaiJ9](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-56?atlOrigin=eyJpIjoiYzE1OTYxNGIxYTNiNGFjOTlhYzI4ZWU4NWUwZDAyZjUiLCJwIjoiaiJ9)
- Pull Request Link: [https://bitbucket.org/%7Be2ed853e-522c-4353-a777-1ae63bb4bd07%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/pull-requests/22](https://bitbucket.org/%7Be2ed853e-522c-4353-a777-1ae63bb4bd07%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/pull-requests/22)

## Prajan: “Initialized the API Gateway, defined the Project Service database schema and data models, and built the Auth0 authentication flow for the frontend, including login and attaching the access token to gateway requests.”

### Jira Task [SCRUM-54](https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-54): Initialize API Gateway Framework and Base Configuration

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-54](https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-54)
- Commits Link: https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/d8aabcb5597fa249699d60fc1b3b33ab43ea0bd0

### Jira Task [SCRUM-61](https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-61): Define Database Schema and Data Models for Projects

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-61](https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-61)
- Pull Request Link: [https://bitbucket.org/%7Be2ed853e-522c-4353-a777-1ae63bb4bd07%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/pull-requests/1](https://bitbucket.org/%7Be2ed853e-522c-4353-a777-1ae63bb4bd07%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/pull-requests/1)

### Jira Task [SCRUM-73](https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-73): Configure Auth0 for frontend

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-73](https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-73)
- Pull Request Link: [https://bitbucket.org/%7Be2ed853e-522c-4353-a777-1ae63bb4bd07%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/pull-requests/11](https://bitbucket.org/%7Be2ed853e-522c-4353-a777-1ae63bb4bd07%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/pull-requests/11)

### Jira Task [SCRUM-9](https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-9): Build Auth0 login page using AuthService

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-9](https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-9)
- Pull Request Link: [https://bitbucket.org/%7Be2ed853e-522c-4353-a777-1ae63bb4bd07%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/pull-requests/19](https://bitbucket.org/%7Be2ed853e-522c-4353-a777-1ae63bb4bd07%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/pull-requests/19)

### Jira Task [SCRUM-76](https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-76): Attach access token to Gateway requests

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-76](https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-76)
- Pull Request Link: [https://bitbucket.org/%7Be2ed853e-522c-4353-a777-1ae63bb4bd07%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/pull-requests/20](https://bitbucket.org/%7Be2ed853e-522c-4353-a777-1ae63bb4bd07%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/pull-requests/20)

## Mohit: “Implemented API Gateway CORS and Redis-backed rate limiting, centralized gateway logging and error handling, project form validation tests, and frontend/backend integration.”

### Jira Task [SCRUM-57](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-57): Configure CORS and Rate Limiting

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-57](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-57)
- Branch: `feature/SCRUM-57-cors-rate-limiting`
- Pull Request Link: [PR #5](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/5)
- Commit: [d05a3e4 - Configure global CORS policy for frontend clients](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/d05a3e4)
- Commit: [678b2b5 - Add Redis-backed rate limiting to API Gateway](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/678b2b5)
- Commit: [0002b98 - Add Kubernetes Redis support for Gateway rate limiting](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/0002b98)
- Commit: [86384bd - Document CORS and Redis rate limiting](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/86384bd)
- Additional Fix Branch: `fix/SCRUM-57-gateway-foundation-blockers`
- Additional Fix Pull Request: [PR #4](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/4)
- Commit: [0a82c86 - Align Spring Cloud with Spring Boot 4.1.1](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/0a82c86)
- Commit: [b6db274 - Fix API Gateway route configuration loading](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/b6db274)

### Jira Task [SCRUM-58](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-58): Centralized Logging and Error Handling

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-58](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-58)
- Branch: `feature/SCRUM-58-centralized-logging-error-handling`
- Pull Request Link: [PR #13](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/13)
- Commit: [364fa18 - Add correlated upstream failure logging](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/364fa18)
- Commit: [61418fd - Add standardized unexpected Gateway error handling](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/61418fd)

### Jira Task [SCRUM-12](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-12): Project Form Unit Tests

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-12](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-12)
- Branch: `feature/SCRUM-12-project-form-unit-tests`
- Pull Request Link: [PR #21](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/21)
- Commit: [5ddbbda - Add project form validation unit tests](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/5ddbbda)

### Jira Task [SCRUM-72](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-72): Test and Integrate Frontend with Backend

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-72](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-72)
- Branch: `feature/SCRUM-72-test-integrate-backend`
- Pull Request Link: [PR #24](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/24)
- Commit: [61625b6 - Integrate frontend with Project Service](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/61625b6)


## Himson: “Created login/logout UI, Added loading and error handling across the interface, Implemented Rverse Proxy and Request Routing Logic, Protected authenticated frontend routes.”

### Jira Task [SCRUM-74](https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-74): Create Login/Logout UI

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-74](https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-74)
- Pull Request Link: [https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/15](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/15)

### Jira Task [SCRUM-55](https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-55): Implement Rverse Proxy and Request Routing Logic

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-55](https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-55)
- Pull Request Link: [https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/6](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/6)

### Jira Task [SCRUM-71](https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-71): Adding loading and error handling across the interface

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-71](https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-71)
- Pull Request Link: [https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/17](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/17)

### Jira Task [SCRUM-75](https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-75): Protect authenticated frontend routes

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-75](https://cs3398-jawa-f26.atlassian.net/jira/software/projects/SCRUM/boards/1?filter=&groupBy=assignee&selectedIssue=SCRUM-75)
- Pull Request Link: [https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/23](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/23)



## Kripa: “Developed the frontend project dashboard and details pages, designed the project creation form, and connected project workflows to the backend API.”

### Jira Task [SCRUM-69](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-69): Implement the API service for gateway communication

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-69](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-69)
- Commit Link: [61ebeaf](https://bitbucket.org/cs3398-jawa-f26/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/commits/61ebeaf7de57584cab26dbb92e4d57014ad889ad)

### Jira Task [SCRUM-70](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-70): Build the project pages

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-70](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-70)
- Pull Request Link: [https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/7](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/7)
- Pull Request Link: [https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/10](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/10)

### Jira Task [SCRUM-7](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-7): Design project creation form

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-7](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-7)
- Pull Request Link: [https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/12](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/12)

### Jira Task [SCRUM-10](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-10): Connect frontend form to backend API

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-10](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-10)
- Pull Request Link: [https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/16](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/16)

# Sprint 2 plan

Sprint 2 will focus on collecting the remaining project and user metadata needed by Garage and laying the foundation for asynchronous AI-powered diagnosis.

The main areas are:

- Frontend product and setup flows
- Project Service expansion (Adding more api endpoints for gathering information about clients projects and sharing the information with other services)
- Repository OAuth integrations
- User Service creation
- Diagnosis Service foundation
- Azure Service Bus worker flow
- Local vs production credential handling

### Trey
- Expand the Project Service with additional APIs for collecting and managing client project metadata.
- Add support for project repositories, components, and client database information.
- Create aggregate endpoints for loading complete project details and providing project context to other services.
### Komal
- Design the User Service metadata schema with an internal UUID, Auth0 `sub`, username, email, connection and identity metadata, and optional first and last names editable through Profile Settings.
- Implement user CRUD endpoints for creating, retrieving, updating, and deleting users.
- Add an internal User Service endpoint that resolves an Auth0 `sub` to the corresponding Garage UUID.
- Update the API Gateway to validate every JWT, extract the Auth0 `sub`, resolve and cache only the `auth0_sub` to internal UUID mapping in Redis, attach the UUID as `X-User-Id`, and forward the request to downstream services.
### Prajan
- Create the Diagnosis Service as a standalone service with health endpoints, environment configuration, a Docker setup, and an API Gateway route.
- Design the Diagnosis Service data model for diagnosis runs and findings, including each bottleneck's severity, affected component, evidence, and recommendation.
- Implement endpoints to start a diagnosis for a project, check its status, retrieve its results, and list a project's diagnosis history.
- Build the analysis pipeline that loads project context from the Project Service, sends it to an LLM through a provider-agnostic interface, and parses the response into structured bottleneck findings.
- Add a follow-up conversation endpoint so users can question a diagnosis finding, answered from the stored evidence, with tests that use a mocked LLM.
### Mohit
- Implement the repository integration layer for connecting Garage projects to external source-control providers.
- Create a `CredentialStore` abstraction for securely storing and retrieving repository OAuth credentials.
- Implement development credential storage using Kubernetes Secrets.
- Implement GitHub and Bitbucket OAuth authorization flows and repository discovery.
- Add integration and failure-case tests for repository authentication and credential handling.
- If time permits, extend repository integrations to Azure Repos and implement Azure Key Vault credential storage for production.
### Himson
- Implement the Diagnosis Service API as the boundary between the frontend, the diagnosis/job database, and Azure Service Bus.
- Define the diagnosis and diagnosis job schemas, including persistent job state (`QUEUED`, `RUNNING`, `RETRYING`, `COMPLETED`, `FAILED`).
- Implement diagnosis create/read APIs and status retrieval endpoints.
- Create diagnosis and job records on request and publish jobs to Azure Service Bus.
- Define the shared Service Bus message contract (`jobId`, `diagnosisId`, `projectId`) with the Diagnosis Worker owner.
- Implement job state management and valid state transitions as the worker reports progress.
- Add page-specific WebSocket updates so the frontend receives live diagnosis status changes.
- Add integration and failure-case tests for job creation, message publishing, and state transitions.


### Kripa
- Develop backend integration tests for Project Service metadata APIs, covering data persistence, input validation, and project ownership restrictions.
- Verify that the project details and diagnosis context endpoints return consistent metadata for frontend and diagnosis workflows.
- Build the frontend client database configuration interface and connect it to the Project Service APIs.
- Extend the project overview to display available component, repository, and database metadata, including loading, empty, and error states.
- Add frontend tests for configuration submissions and project metadata display, and coordinate API integration with Trey.

# Sprint 2 Review

## Trey: “Configured the Azure development environment and deployment infrastructure while developing frontend project management and navigation features.”

### Jira Task [SCRUM-93](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-93): Set Up Azure Development Environment

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-93](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-93)
- Commit Link: [f737d59](https://bitbucket.org/cs3398-jawa-f26/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/commits/f737d59ded5ab18e55716e5e7ca0ca0534c60657)
- Pull Request Link: [PR #32](https://bitbucket.org/%7Be2ed853e-522c-4353-a777-1ae63bb4bd07%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/pull-requests/32)

### Jira Task [SCRUM-95](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-95): Create Development Deployment Pipeline

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-95](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-95)
- Commit Link: [c4c29ac](https://bitbucket.org/%7B%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/commits/c4c29ac32c26a9f7a197616a6780dbdc32395d59)
- Pull Request Link: [PR #35](https://bitbucket.org/%7Be2ed853e-522c-4353-a777-1ae63bb4bd07%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/pull-requests/35)

### Jira Task [SCRUM-94](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-94): Configure Garage Services for Azure Container Apps Deployment

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-94](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-94)
- Commit Link: [d6f50f7](https://bitbucket.org/%7B%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/commits/d6f50f7c87282c54e27f2278d39f35dbeb0a27ab)
- Pull Request Link: [PR #34](https://bitbucket.org/%7Be2ed853e-522c-4353-a777-1ae63bb4bd07%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/pull-requests/34)

### Jira Task [SCRUM-84](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-84): Create Project Details Home Page

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-84](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-84)
- Commit Link: [a8e3f5c](https://bitbucket.org/%7B%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/commits/a8e3f5c0489d09e709c1e80ca0eff56ba9ffd8d1)
- Pull Request Link: [PR #26](https://bitbucket.org/%7Be2ed853e-522c-4353-a777-1ae63bb4bd07%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/pull-requests/26)

### Jira Task [SCRUM-85](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-85): Create Product Detail and Product Entry Flows

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-85](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-85)
- Commit Link: [44f0c56](https://bitbucket.org/%7B%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/commits/44f0c56ec3e3fceff1c1a84046b61c05656bb9a8)
- Pull Request Link: [PR #50](https://bitbucket.org/%7Be2ed853e-522c-4353-a777-1ae63bb4bd07%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/pull-requests/50)

## Komal: “Created the User Service, implemented authenticated user creation and profile management, integrated identity resolution with the API Gateway, added account-deletion messaging, and expanded automated test coverage.”

### Jira Task [SCRUM-97](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-97): Create Initial User Service Scaffolding with Docker Configuration and Settings

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-97](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-97)
- Branch: `feature/SCRUM-97CreateinitialUserServiceScaffoldingwithdockerconfigurationsettings`
- Pull Request Link: [PR #27](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/27)
- Merge Commit: [30572cc - Merge initial User Service scaffolding](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/30572ccc0fe2432ebb53ad558c484bf9e8ca4ceb)

### Jira Task [SCRUM-39](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-39): Implement User Creation

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-39](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-39)
- Branch: `feature/SCRUM39-ImplementUserCreation`
- Pull Request Link: [PR #36](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/36)
- Merge Commit: [f3eab50 - Merge User Service persistence and user creation](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/f3eab500981b7d67668907420ff44245f289477a)

### Jira Task [SCRUM-111](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-111): Implement User Creation Part 2

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-111](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-111)
- Branch: `feature/SCRUM-111-ImplementUserCreationPart2`
- Pull Request Link: [PR #39](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/39)
- Merge Commit: [9b3fc1d - Merge just-in-time user provisioning](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/9b3fc1de58362fa3d4654348e4462ce0ad99bfa1)

### Jira Task [SCRUM-86](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-86): Complete User Service CRUD and Identity Resolution

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-86](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-86)
- Branch: `feature/SCRUM-89-CompleteUserServiceCRUDandIdentityResolution`
- Pull Request Link: [PR #52](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/52)
- Merge Commit: [7aea0d1 - Merge profile, lifecycle, deletion, and messaging support](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/7aea0d1bb3a24e67454045ba2613d3b902736377)

### Jira Task [SCRUM-40](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-40): Implement Current User Retrieval Endpoint

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-40](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-40)
- Branch: `feature/SCRUM-40-ImplementCurrentUserRetrievalEndpoint`
- Pull Request Link: [PR #54](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/54)
- Merge Commit: [a47f1e7 - Merge current-user retrieval and integration tests](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/a47f1e75f9ceeb588f793110a4ab7785e7451663)

### Jira Task [SCRUM-41](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-41): Create Unit Tests for the User Service

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-41](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-41)
- Branch: `feature/SCRUM-41CreateUnitTestsfortheUserService`
- Pull Request Link: [PR #60](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/60)
- Merge Commit: [4748df9 - Merge User Service validation and identity tests](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/4748df936b64c97f99ccc9f452c9bfe188cfd2e8)
## Mohit: Implemented Project Service context APIs and client database metadata support, built project setup and configuration interfaces, added repository configuration UI, and implemented project editing and visual polish.

### Jira Task [SCRUM-81](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-81): Expand Project Service API for Project Context

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-81](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-81)
- Branch: `feature/SCRUM-81-project-context-api`
- Pull Request Link: [PR #47](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/47)
- Commit: [d09a09c - Add project context repository aggregation](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/d09a09c)
- Commit: [0d1d175 - Add project component context aggregation](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/0d1d175)
- Commit: [ad53d68 - Add relationship context aggregation](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/ad53d68)
- Commit: [eb0d818 - Add environment context aggregation](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/eb0d818)
- Commit: [cceb3ae - Add integration context aggregation](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/cceb3ae)
- Commit: [8123f36 - Add database metadata context aggregation](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/8123f36)
- Commit: [4c77504 - Harden project context endpoint coverage](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/4c77504)
- Commit: [ffc1898 - Harden project context CI validation](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/ffc1898)
- Commit: [05e5df3 - Stabilize PostgreSQL integration test contexts](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/05e5df3)
- Commit: [1395689 - Reset PostgreSQL test contexts before each class](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/1395689)
- Commit: [5ad0886 - Add frontend project details aggregate](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/5ad0886)
- Commit: [6ea4b8f - Add repository metadata creation API](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/6ea4b8f)
- Commit: [1e3fe84 - Add repository metadata read APIs](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/1e3fe84)
- Commit: [448c001 - Add repository metadata update API](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/448c001)
- Commit: [2029b16 - Add repository metadata deletion API](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/2029b16)
- Commit: [c768864 - Add project component creation API](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/c768864)
- Commit: [e83fb46 - Add project component read APIs](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/e83fb46)
- Commit: [efe2996 - Add project component update API](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/efe2996)
- Commit: [302da26 - Add project component deletion API](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/302da26)
- Commit: [a95438e - Add database table metadata creation API](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/a95438e)
- Commit: [8c2705e - Add database table metadata read APIs](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/8c2705e)
- Commit: [c7acd17 - Add database table metadata update API](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/c7acd17)
- Commit: [cc6770f - Add database table metadata deletion API](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/cc6770f)
- Merge Commit: [42c5f0f - Squash merged in feature/SCRUM-81-project-context-api](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/42c5f0f)

### Jira Task [SCRUM-96](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-96): Add Database Table for Client Database Context

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-96](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-96)
- Branch: `feature/SCRUM-96-client-database-context-table`
- Pull Request Link: [PR #46](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/46)
- Commit: [0d3852d - Add client database context table](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/0d3852d)
- Merge Commit: [08802d9 - Squash merged in feature/SCRUM-96-client-database-context-table](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/08802d9)

### Jira Task [SCRUM-106](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-106): Create Project Setup and Component Configuration UI

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-106](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-106)
- Branch: `feature/SCRUM-106-project-setup-component-configuration-ui`
- Pull Request Link: [PR #33](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/33)
- Commit: [5c6501a - Render project components from project context](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/5c6501a)
- Commit: [ae549bd - Add component configuration form](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/ae549bd)
- Commit: [a11663e - Show newly configured components in project details](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/a11663e)
- Commit: [68a57c5 - Add database tables dashboard panel](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/68a57c5)
- Commit: [757a78e - Add latest findings dashboard panel](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/757a78e)
- Commit: [47a3346 - Unify project details dashboard panels](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/47a3346)
- Commit: [5aa7c29 - Refine dashboard and component setup interactions](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/5aa7c29)
- Commit: [f31525e - Add predeployment diagnosis dashboard](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/f31525e)
- Commit: [0fced46 - Format project details frontend files](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/0fced46)
- Merge Commit: [92940e7 - Squash merged in feature/SCRUM-106-project-setup-component-configuration-ui](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/92940e7)

### Jira Task [SCRUM-107](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-107): Create Client Database and Repository Configuration UI

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-107](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-107)
- Branch: `feature/SCRUM-107-client-database-repository-configuration-ui`
- Pull Request Link: [PR #55](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/55)
- Commit: [8d91ae6 - Add project settings repository integrations UI](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/8d91ae6)
- Merge Commit: [7660744 - Squash merged in feature/SCRUM-107-client-database-repository-configuration-ui](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/7660744)

### Jira Task [SCRUM-108](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-108): Project Editing and Visual Polish

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-108](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-108)
- Branch: `feature/SCRUM-108-project-editing-visual-polish`
- Pull Request Link: [PR #59](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/59)
- Commit: [7cf3f84 - Implement project editing and navbar visual polish](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/7cf3f84)
- Commit: [6cf82f6 - Polish project general settings layout](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/6cf82f6)
- Commit: [e3f3b16 - Refine project settings save behavior](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/e3f3b16)
- Merge Commit: [f8dfbe9 - Squash merged in feature/SCRUM-108-project-editing-visual-polish](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/f8dfbe9)

## Prajan: Built the Diagnosis Service pipeline: the shared diagnosis contract, benchmark spec compilation, ranked AI recommendations grounded in project context, sandbox variant planning, scoring, in-process diagnosis jobs, and real benchmarking of the recommended code changes in Docker sandboxes.

### Jira Task [SCRUM-105](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-105): Define Shared Diagnosis Contract

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-105](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-105)
- Branch: `feat/SCRUM-105-Define-shared-diagnosis-contract`
- Pull Request Link: [PR #31](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/31)
- Commit: [c42d735 - Add benchmark spec and locked spec schemas](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/c42d735)
- Commit: [ad24a7d - Add recommendation, recommendation list and variant schemas](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/ad24a7d)
- Commit: [019c0e3 - Add benchmark result and diagnosis result schemas](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/019c0e3)
- Commit: [86efa7a - Record variants that break a spec constraint](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/86efa7a)
- Merge Commit: [4910be5 - Squash and Merged in feat/SCRUM-105-Define-shared-diagnosis-contract (pull request #31)](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/4910be5)

### Jira Task [SCRUM-98](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-98): Compile the Benchmark Spec from the User Prompt

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-98](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-98)
- Branch: `SCRUM-98-Compile-the-benchmark-spec-from-the-user-prompt`
- Pull Request Link: [PR #43](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/43)
- Pull Request Link: [PR #45](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/45)
- Commit: [c2a8a97 - Add jsonschema dependency](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/c2a8a97)
- Commit: [b00faa6 - Load the contract schemas and validate a benchmark spec](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/b00faa6)
- Commit: [aaac129 - Add rfc8785 dependency](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/aaac129)
- Commit: [1df7bce - Lock a benchmark spec with a canonical hash](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/1df7bce)
- Commit: [5258699 - Read the model reply and build the spec prompts](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/5258699)
- Commit: [1498fdb - Compile a locked benchmark spec from a user goal](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/1498fdb)
- Commit: [0a21cdf - Export the spec compiler and document how to call it](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/0a21cdf)
- Merge Commit: [90bf2fb - Merged in SCRUM-98-Compile-the-benchmark-spec-from-the-user-prompt (pull request #43)](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/90bf2fb)
- Merge Commit: [ed60fb1 - Merged in SCRUM-98-Compile-the-benchmark-spec-from-the-user-prompt (pull request #45)](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/ed60fb1)

### Jira Task [SCRUM-99](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-99): Generate Five Ranked Recommendations with the LLM

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-99](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-99)
- Branch: `SCRUM-99-Generate-five-ranked-recommendations-with-the-LLM`
- Pull Request Link: [PR #49](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/49)
- Commit: [d80ca13 - Validate a list of ranked recommendations](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/d80ca13)
- Commit: [fdf58f5 - Build the recommendation prompts from project context](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/fdf58f5)
- Commit: [4828b65 - Split JSON object extraction from the spec reply check](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/4828b65)
- Commit: [ca346df - Generate five ranked recommendations from a locked spec](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/ca346df)
- Commit: [9ce0ce8 - Updated README.md](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/9ce0ce8)
- Merge Commit: [b18c25e - Squash Merged in SCRUM-99-Generate-five-ranked-recommendations-with-the-LLM (pull request #49)](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/b18c25e)

### Jira Task [SCRUM-100](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-100): Plan the Sandbox Variants

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-100](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-100)
- Branch: `SCRUM-100-Plan-the-sandbox-variants`
- Pull Request Link: [PR #53](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/53)
- Commit: [26e8850 - Check a plan of sandbox variants](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/26e8850)
- Commit: [38875c1 - Plan which recommendations go in each sandbox](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/38875c1)
- Commit: [1814832 - Test the variant planner end to end and document it](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/1814832)
- Merge Commit: [8238d35 - Squash Merged in SCRUM-100-Plan-the-sandbox-variants (pull request #53)](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/8238d35)

### Jira Task [SCRUM-101](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-101): Score the Variants and Pick a Winner

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-101](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-101)
- Branch: `SCRUM-101-Score-the-variants-and-pick-a-winner`
- Pull Request Link: [PR #56](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/56)
- Commit: [0bc2dc8 - Check the benchmark runs before scoring](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/0bc2dc8)
- Commit: [d6e16e0 - Summarise and score each variant](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/d6e16e0)
- Commit: [ed955e0 - Decide the winner and build the diagnosis result](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/ed955e0)
- Commit: [92fcf9c - Add the scoring HTTP endpoint](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/92fcf9c)
- Commit: [caf0d31 - Export the scoring package and document its rules](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/caf0d31)
- Merge Commit: [5c3d487 - Merged in SCRUM-101-Score-the-variants-and-pick-a-winner (pull request #56)](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/5c3d487)

### Jira Task [SCRUM-88](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-88): Run Diagnosis Jobs In-Process

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-88](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-88)
- Branch: `SCRUM-88-Run-diagnosis-jobs-in-process`
- Pull Request Link: [PR #58](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/58)
- Commit: [a04ffae - Reject invalid scoring input before jobs depend on it](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/a04ffae)
- Commit: [e4c44b6 - Define the job message and status lifecycle](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/e4c44b6)
- Commit: [4e062cb - Add a pluggable benchmark runner with a simulated backend](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/4e062cb)
- Commit: [00b6d02 - Chain spec, recommendations, variants, benchmark and scoring](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/00b6d02)
- Commit: [82a3df7 - Run diagnosis jobs in-process with retries](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/82a3df7)
- Commit: [45a25d2 - Export the job runner and document the lifecycle](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/45a25d2)
- Merge Commit: [56905c0 - Squash Merged in SCRUM-88-Run-diagnosis-jobs-in-process (pull request #58)](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/56905c0)

### Jira Task [SCRUM-112](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-112): Ground Recommendations in Project Context

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-112](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-112)
- Branch: `SCRUM-112-Ground-recommendations-in-project-context`
- Pull Request Link: [PR #63](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/63)
- Commit: [f3c9cba - Keep jobs moving when a claim fails or cannot resume](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/f3c9cba)
- Commit: [9876bdb - Read components, relationships and database tables into the job](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/9876bdb)
- Commit: [151b939 - Show the model the project's components, relationships and tables](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/151b939)
- Commit: [91fcb7a - Finish a diagnosis after the recommendations when nothing can benchmark it](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/91fcb7a)
- Commit: [b34f795 - Back every recommendation with evidence our own checks found](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/b34f795)
- Merge Commit: [5f0ba62 - Squash Merged in SCRUM-112-Ground-recommendations-in-project-context (pull request #63)](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/5f0ba62)

### Jira Task [SCRUM-103](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-103): Benchmark Recommendations in Docker Sandboxes

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-103](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-103)
- Branch: `SCRUM-103-Benchmark-recommendations-in-Docker-sandboxes`
- Pull Request Link: [PR #67](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/67)
- Commit: [af07394 - Test a diagnosis end to end through the API](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/af07394)
- Commit: [5da74cf - Read the repository's code in the end-to-end test](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/5da74cf)
- Commit: [93c0b84 - Add the sandbox target and patch contracts](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/93c0b84)
- Commit: [3020e00 - Turn recommendations into exact code edits](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/3020e00)
- Commit: [d76e3b1 - Unpack the repository safely and patch a copy per variant](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/d76e3b1)
- Commit: [14d4cba - Add the k6 benchmark harness](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/14d4cba)
- Commit: [78f967b - Receive sandbox results through an internal endpoint](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/78f967b)
- Commit: [bfe8087 - Measure the variants in sandboxes](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/bfe8087)
- Commit: [5601dbe - Run the variants in Docker sandboxes](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/5601dbe)
- Commit: [a62190e - Measure a sample service end to end and pin sandbox cores](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/a62190e)
- Merge Commit: [a42f9d4 - Squash Merged in SCRUM-103-Benchmark-recommendations-in-Docker-sandboxes (pull request #67)](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/a42f9d4)

## Kripa: “Built the Diagnosis Service foundation, real LLM provider fallback, persistent diagnosis data, diagnosis APIs, repository file retrieval, and pipeline integration tests.”

All pull requests below were merged into `develop`. Live Jira confirmed SCRUM-89, SCRUM-104, SCRUM-51, SCRUM-31, SCRUM-33, and SCRUM-32 as Done and assigned to Kripa on November 2, 2026.

### Jira Task [SCRUM-89](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-89): Implement Python Worker

Created the FastAPI Diagnosis Service skeleton, environment configuration, health endpoint, and asynchronous provider-independent LLM interface with focused tests.

- Jira Link: [SCRUM-89](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-89)
- Branch: `feature/SCRUM-89-diagnosis-service-skeleton`
- Pull Request Link: [PR #29](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/29)
- Commit: [7904db0 - Add Diagnosis Service skeleton](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/7904db0e05795c86ed4906e3fd85ff74a30623bf)
- Commit: [6244dde - Add async LLM interface and mock](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/6244ddef217a5a4ce5f9ebc7d98dd8c21b807db5)
- Commit: [a59d36a - Add environment-based service configuration](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/a59d36af0b94654ac9f1986f14ddcfb4709d5745)
- Commit: [5bf81fe - Add asynchronous health endpoint](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/5bf81fedcb4c408ccfbbab7034a037d426789a03)
- Commit: [69ee926 - Select LLM client from configuration](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/69ee926aceec422202e20b2feca2dc8f2ed35d5a)
- Commit: [8f81a8d - Add curiosity report and grade](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/8f81a8dab9e6a3e694a652338af5a57abb107704)
- Commit: [e6a017f - Sync branch with develop](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/e6a017f5591351b9a3bb5c95f78bed8363e644d3)
- Commit: [cb19ceb - Include latest develop updates](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/cb19ceb32fc093bf8cebd60118c8edc23bcbeff8)
- Commit: [8fa5523 - Centralize Python ignore rules](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/8fa552345345e46c6ef0cabc4eb7797b264dd136)
- Merge Commit: [0680085](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/06800853d3ba4cee7c5bc8f4deca7ba913b59fc0)

### Jira Task [SCRUM-104](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-104): Containerize the Diagnosis Service and route it through the API Gateway

Added the Diagnosis Service Docker image, Compose configuration, and shared gateway routes, with documented local verification.

- Jira Link: [SCRUM-104](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-104)
- Branch: `feature/SCRUM-104-containerize-diagnosis-service`
- Pull Request Link: [PR #37](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/37)
- Commit: [d38676d - Add Diagnosis Service container image](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/d38676d5a80ba1ec670172b663e76a94c25c3f8c)
- Commit: [9543048 - Connect Diagnosis Service through shared gateway routes](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/9543048f059bce1f113dd53097aab4881839a0ab)
- Commit: [64795ba - Document verified gateway integration](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/64795ba73e1e9a8dade3ba44ccd4a9eb27538a94)
- Commit: [726568b - Add curiosity report and assessment](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/726568b9789aeb3cebad78e6baf9ebe4436913ca)
- Commit: [b2aa450 - Align Diagnosis environment with dev-local](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/b2aa450cdd6983c62198e39204d3e900e259c243)
- Merge Commit: [3f46e1a](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/3f46e1ae75e7b70d3976953aebe7135fb4d128ca)

### Jira Task [SCRUM-51](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-51): Implement Primary Provider and Fallback Flow

Integrated Gemini as the primary LLM provider and OpenAI as the fallback, with timeouts, clear provider failures, runtime credential configuration, and automated failure-case tests.

- Jira Link: [SCRUM-51](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-51)
- Branch: `feature/SCRUM-51-implement-primary-provider-fallback`
- Pull Request Link: [PR #38](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/38)
- Commit: [e0effa4 - Design LLM provider integration with Gemini primary and OpenAI fallback](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/e0effa4219f13e1b130271e0a4902f5afb0d4931)
- Commit: [17367b7 - Add provider dependencies and require real LLM credentials](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/17367b7ceb8d9b6ac91f0dc0cc088f27d2060031)
- Commit: [3d982de - Implement Gemini and OpenAI provider classes](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/3d982def4f8e2cf8aa2e79dbe9c81b11b03d07dc)
- Commit: [31bbc90 - Implement fallback coordinator and update factory](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/31bbc9028b6811867daff12987937f397997036c)
- Commit: [af5a80b - Update Docker and credential configuration](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/af5a80bb1dd9183409a321dff8aaa73f5905be99)
- Commit: [45504e1 - Add comprehensive tests and update documentation](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/45504e13f5dadcce098a2f2a37286dedf8588b3b)
- Commit: [c3a88d1 - Document verification status in README](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/c3a88d19f4b6c0a814d55988e7d42964836e02a9)
- Commit: [47f6848 - Add curiosity report and grade](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/47f68486c82a27657ab38581fdb1d0bac3141916)
- Merge Commit: [6e364fa](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/6e364fa0864d02fad16443e513079b6cbfb12469)
- CI Fix Branch: `fix/SCRUM-51-diagnosis-ci-tests`
- CI Fix Pull Request: [PR #41](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/41)
- CI Fix Commit: [0c9fef4 - Fix Diagnosis Service CI tests](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/0c9fef4843658e7ba05f71db5b9ceae402ad4896)
- CI Fix Merge Commit: [d0fba91](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/d0fba91201503141ead7feb4cee0ea9632da0566)

### Jira Task [SCRUM-31](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-31): Define Diagnosis Data Model

Implemented PostgreSQL persistence and migrations for diagnoses, jobs, locked specs, recommendations, variant plans, benchmark measurements, and final results, with validation and transaction tests.

- Jira Link: [SCRUM-31](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-31)
- Branch: `feature/SCRUM-31-diagnosis-data-model`
- Pull Request Link: [PR #51](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/51)
- Commit: [19b8296 - Document diagnosis and job storage design](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/19b8296cb79341ed8aca32bf5c50b47fd941264e)
- Commit: [c68d68d - Add database connection setup](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/c68d68db916dbffb4888050253cfefa0c78bd2cc)
- Commit: [e5429ff - Add diagnosis and job persistence](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/e5429ff9681af76fb8517a1b0b33e80f5d8f2638)
- Commit: [a345d8c - Persist locked benchmark specs](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/a345d8cd13806bb861f570eb6ac0fb1f61a2e6d5)
- Commit: [91ca997 - Persist ranked recommendations](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/91ca997b4013413d87d5db29b3ac2d32b6df46a7)
- Commit: [390e25d - Persist experiment variant plans](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/390e25d095a810fc02d42974c2d93df8b1615b14)
- Commit: [2df1156 - Persist benchmark runs and metrics](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/2df1156900b0ac80e60a04e5881694bfdefd4aeb)
- Commit: [648f81e - Persist final diagnosis results](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/648f81e1ecc3af9a76000ba416573efab8192e66)
- Commit: [b0d5a65 - Add curiosity report and assessment](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/b0d5a6578bac3c3d95568e830331d0417ea12da7)
- Merge Commit: [1d2e64d](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/1d2e64db3ddc0d47bf429faf26e4eef8f16f31a6)

### Jira Task [SCRUM-33](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-33): Create Diagnosis Endpoint

Implemented diagnosis creation, retrieval, spec confirmation, result retrieval, and paginated listing; added ownership checks, consistent error responses, background job dispatch, startup recovery for queued/retrying jobs, and database/container packaging.

- Jira Link: [SCRUM-33](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-33)
- Branch: `feature/SCRUM-33-diagnosis-endpoints`
- Pull Request Link: [PR #61](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/61)
- Commit: [e4ccb02 - Fix gateway routing for project-nested diagnosis endpoints](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/e4ccb02aeee3b05fee62ba6ca81b0e14c609d0b0)
- Commit: [109294a - Implement HTTP foundation for diagnosis endpoints](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/109294a7f640c9d39e93cea0cd8c72339e38be6e)
- Commit: [bc0c1f4 - Implement GET /diagnoses/{id} endpoint](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/bc0c1f405f4b887da565c9924f21aa36160850b7)
- Commit: [e277d6e - Implement POST /projects/{projectId}/diagnoses endpoint](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/e277d6e512755a9d896edc1c73f657ed5bf8807c)
- Commit: [4d6a57e - Implement GET /projects/{projectId}/diagnoses/{id}/result endpoint](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/4d6a57e81d23532b466e3d9c8f0b00871e986966)
- Commit: [0c0ce4d - Queue the draft-spec job when a diagnosis is created](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/0c0ce4d1c3bc624f6586e90a7936d4ffdf5996be)
- Commit: [a74747f - Resume queued and retrying jobs at startup](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/a74747f973bbf2c96af9551bc2d0f748f5465359)
- Commit: [e53d4f8 - Show the latest job status and error on diagnoses](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/e53d4f819fbd0518f06d2680722173e92e72e78f)
- Commit: [d964989 - Add the endpoint that confirms a drafted spec](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/d9649896dc63665d01d459efa265c6288b85f40e)
- Commit: [d02bbc2 - Package the Diagnosis Service with its database and contracts](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/d02bbc2b73d89ede9dfaf4b2039bf66151cb07f9)
- Commit: [7c86a44 - Add the diagnosis history list endpoint](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/7c86a44cf0cdb85329796e729d8b09c170a3725d)
- Commit: [48793f1 - Add curiosity report and assessment](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/48793f1a2fd232ae9eac5f78da61224716186b60)
- Merge Commit: [b3983f5](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/b3983f54f85226b7df24457d112d75940ebdc2a9)

### Jira Task [SCRUM-32](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-32): Retrieve Repository Files for Diagnosis

Added internal Project Service file-reading endpoints for GitHub and Bitbucket and connected them to diagnosis spec confirmation, with read budgets, component-based selection, secret-file filtering, content redaction, warnings, and stored-code cleanup.

- Jira Link: [SCRUM-32](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-32)
- Branch: `feature/SCRUM-32-repository-file-retrieval`
- Pull Request Link: [PR #64](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/64)
- Commit: [4f540d2 - Choose which repository files go into the analysis context](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/4f540d2f3ea281a0464c3e9b8ef17e6829d7647a)
- Commit: [2ddade7 - Let the repository providers list and read a branch's files](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/2ddade763e23dbb5cc591433c25082466c7fe6d4)
- Commit: [2306bae - Group the repository integration classes by job](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/2306baee6a95efbf025665d0d166d0cdfc1bc8f9)
- Commit: [5795a13 - Add internal endpoints for reading a repository's files](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/5795a13839804f00b77e6b6a88a169c45b2b0f3c)
- Commit: [2bedd93 - Require a shared secret for internal endpoints](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/2bedd939236805dcbb079611345132ba8ab9f44e)
- Commit: [c0a3631 - Gather a project's repository files within budgets](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/c0a36315c243b1c339c2aa78f5cfb787046e721e)
- Commit: [a42aee0 - Report provider failures and refused requests neutrally](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/a42aee0760207413ad77a49dff52bfcc4c050015)
- Commit: [2ee8a91 - Read repository files through Project Service](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/2ee8a91f59d73d4f68a44ede8772440b55e09239)
- Commit: [bea7075 - Ask for a reconnect when the provider rejects the credential](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/bea70757a429ac74bb3aeb256cf078383f798574)
- Commit: [3256684 - Read only the code the analysis needs](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/3256684fa4b7de58e25e1b8cc5d174eed73c1cd5)
- Commit: [c7d536d - Remove secrets from files before analysis](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/c7d536d15553ed23531433601d7fd7c2b7c811d8)
- Commit: [328dc3c - Delete stored raw code once a diagnosis ends](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/328dc3c9e7bde29002a8901df0fd113ea9bed925)
- Commit: [5bfa985 - Add repository files and warnings to confirm-spec](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/5bfa985f9616dc86fa8aa8476650c541d58d60ab)
- Commit: [06b0745 - Add curiosity report and grade for dpq18](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/06b07456311eaad0e1537b21734d926de3f5d10f)
- Commit: [f128b15 - Add curiosity report and grade documents](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/f128b15cd716688c0ee7e1baee7cc079ac3d06a9)
- Merge Commit: [c82d116](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/c82d116f7337c635a768457ca42325e43f73114a)

## Himson: “Created diagnosis history page, Implemented Secure Repository Credential Storage, Implemented Repository OAuth Integrations, Implemented API to retrieve diagnosis history”

### Jira Task [SCRUM-23](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-23?atlOrigin=eyJpIjoiMTNmNGYzMWYwYmUxNDg3NmJmNWYwODJmNDVjZDVkNTIiLCJwIjoiaiJ9): Create diagnosis history page

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-23?atlOrigin=eyJpIjoiMTNmNGYzMWYwYmUxNDg3NmJmNWYwODJmNDVjZDVkNTIiLCJwIjoiaiJ9](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-23?atlOrigin=eyJpIjoiMTNmNGYzMWYwYmUxNDg3NmJmNWYwODJmNDVjZDVkNTIiLCJwIjoiaiJ9)
- Commit Link: [0ebee9d](https://bitbucket.org/cs3398-jawa-f26/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/commits/0ebee9d92ce01cbc03ecc17babc9213ac74ad709)
- Pull Request Link: [PR #28](https://bitbucket.org/%7Be2ed853e-522c-4353-a777-1ae63bb4bd07%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/pull-requests/28)

### Jira Task [SCRUM-82](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-82?atlOrigin=eyJpIjoiNjYxNzc4OWM2NTFkNGNkNjgzZGJhNmEyMzMyNGZhZDMiLCJwIjoiaiJ9): Implement Repository OAuth Integrations

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-82?atlOrigin=eyJpIjoiNjYxNzc4OWM2NTFkNGNkNjgzZGJhNmEyMzMyNGZhZDMiLCJwIjoiaiJ9](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-82?atlOrigin=eyJpIjoiNjYxNzc4OWM2NTFkNGNkNjgzZGJhNmEyMzMyNGZhZDMiLCJwIjoiaiJ9)
- Commit Link: [064c7e2](https://bitbucket.org/cs3398-jawa-f26/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/commits/064c7e23361ad9ee96616aed8815fce71d21e956)
- Pull Request Link: [PR #57](https://bitbucket.org/%7Be2ed853e-522c-4353-a777-1ae63bb4bd07%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/pull-requests/57)

### Jira Task [SCRUM-83](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-83?atlOrigin=eyJpIjoiNTI1OGU1YzRlNjQ5NGQzMjgzMWI0MWQ4ZWZkYjk1ZTgiLCJwIjoiaiJ9): Implement Secure Repository Credential Storage

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-83?atlOrigin=eyJpIjoiNTI1OGU1YzRlNjQ5NGQzMjgzMWI0MWQ4ZWZkYjk1ZTgiLCJwIjoiaiJ9](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-83?atlOrigin=eyJpIjoiNTI1OGU1YzRlNjQ5NGQzMjgzMWI0MWQ4ZWZkYjk1ZTgiLCJwIjoiaiJ9)
- Commit Link: [eee6192](https://bitbucket.org/cs3398-jawa-f26/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/commits/eee6192c999abb21437410b7b8184afb78cc3f99)
- Pull Request Link: [PR #40](https://bitbucket.org/%7Be2ed853e-522c-4353-a777-1ae63bb4bd07%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/pull-requests/40)

### Jira Task [SCRUM-22](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-22?atlOrigin=eyJpIjoiNTNiYzc2YjQwOTAyNDlkYWFmZTliOWM0Y2RlMDgyNjciLCJwIjoiaiJ9): Implement API to retrieve diagnosis history

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-22?atlOrigin=eyJpIjoiNTNiYzc2YjQwOTAyNDlkYWFmZTliOWM0Y2RlMDgyNjciLCJwIjoiaiJ9](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-22?atlOrigin=eyJpIjoiNTNiYzc2YjQwOTAyNDlkYWFmZTliOWM0Y2RlMDgyNjciLCJwIjoiaiJ9)
- Commit Link: [bca5ade](https://bitbucket.org/cs3398-jawa-f26/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/commits/bca5ade7888821c76740a876b3b01474c028d1e4)
- Pull Request Link: [PR #66](https://bitbucket.org/%7Be2ed853e-522c-4353-a777-1ae63bb4bd07%7D/%7B5b02e829-89f6-46f8-bbe3-2238a232e3c2%7D/pull-requests/66)

### Jira Task [SCRUM-110](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-110?atlOrigin=eyJpIjoiZGI2YzZkZjNiMThiNDZhYjg5YjMyOWYxYjNhNDIyZDAiLCJwIjoiaiJ9): Terraform Research

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-110?atlOrigin=eyJpIjoiZGI2YzZkZjNiMThiNDZhYjg5YjMyOWYxYjNhNDIyZDAiLCJwIjoiaiJ9](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-110?atlOrigin=eyJpIjoiZGI2YzZkZjNiMThiNDZhYjg5YjMyOWYxYjNhNDIyZDAiLCJwIjoiaiJ9)


# Sprint 3 plan

Sprint 3 will focus on integrating the major Garage workflows built during Sprint 2, improving service boundaries, strengthening the diagnosis and repository workflows, and preparing the application for reliable cloud deployment.

The main areas are:

- Frontend and backend integration
- Repository integration and service separation
- Diagnosis workflow completion and refinement
- Cloud deployment and production readiness
- Integration testing, reliability, and UI/UX polish

### Trey

- Conduct load testing on suspected high-traffic endpoints to identify performance bottlenecks and improve scalability.
- Harden critical services and endpoints based on load-testing results to improve efficiency, reliability, and performance under increased traffic.
- Continue deploying and integrating services in Azure to establish a fully functioning cloud development environment.
- Polish the frontend UI/UX to improve usability, consistency, and the overall user experience.

### Prajan

- Connect sandbox benchmarking to the Project Service repository archive endpoint (with Himson) and add the benchmark target (Dockerfile, port, health path, requests) to project configuration, so diagnoses measure users' real repositories.
- Move sandbox benchmarking from local Docker to Azure sandboxes (SCRUM-91), running each variant on an identical machine, and alternate variants between runs to remove measurement drift.
- Make diagnosis jobs reliable: recover jobs left `RUNNING` after a restart, clean up sandboxes left behind by a crash, and confirm the placeholder default spec values with the team.
- Check recommendation and code-change quality against live Gemini and OpenAI on real projects, and extend the automatic code checks beyond Python.
- Build the follow-up conversation endpoint for diagnosis findings, and complete the frontend-to-Diagnosis Service integration with Mohit (spec confirmation, results, history).

### Mohit

- Continue integrating project configuration workflows with the latest Project Service APIs and shared frontend state.
- Improve repository integration workflows and support the separation of repository access into the Repository Integration Service.
- Refine the predeployment diagnosis experience and complete remaining frontend-to-Diagnosis Service integration.
- Expand frontend and integration test coverage for project configuration, repository integration, and diagnosis workflows.
- Address UI/UX, integration, and reliability issues discovered during Sprint 3 testing and team review.

### Himson

- Build the Project Service repository archive endpoint and connect it to sandbox benchmarking with Prajan, so diagnoses can measure users' real code.
- Lead the move of repository access (GitHub and Bitbucket OAuth, tokens, file reads) into the Repository Integration Service with Mohit.
- Keep repository connections working after restarts by storing tokens in Azure Key Vault, and show "Reconnect needed" when a token is missing.
- Set up GitHub and Bitbucket OAuth for the cloud environment with Trey, with secrets stored in Key Vault.
- Let users pick a component's source path from the repository's file tree, and change or unlink a linked repository.

### Kripa

Proposed work, subject to team planning:

- Integrate Azure Service Bus with the Diagnosis Service API and worker, coordinating the message contract and deployment configuration with the team.
- Strengthen diagnosis job recovery after service restarts, including interrupted runs and reliable retry/failure reporting.
- Expand end-to-end tests for the frontend-to-diagnosis workflow, covering spec confirmation, repository access failures, provider failures, and stored results.
- Verify real GitHub and Bitbucket repository analysis with configured Gemini/OpenAI providers and address issues found during integration testing.

### Komal
- Expand the User Service metadata schema to include username, connection and identity metadata, and optional first and last names editable through Profile Settings.
- Complete any remaining user CRUD behavior for creating, retrieving, updating, and deleting user profiles.
- Add a dedicated internal User Service endpoint that resolves an Auth0 `sub` to the corresponding Garage UUID.
- Add Redis caching in the API Gateway for only the Auth0 `sub`-to-Garage-UUID mapping while continuing to validate JWTs and forward the UUID as `X-User-Id`.

# Sprint 3 Review

## Trey: “Implemented performance benchmarking and optimization for the Project Context endpoint, developed a reusable k6 load testing framework, and refactored repository integration responsibilities into a dedicated microservice.”

### Jira Task [SCRUM-128](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-128): Benchmark and Optimize Project Context Endpoint

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-128](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-128)
- Commit Links: [All Branch Commits](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/branch/perf%2FSCRUM-128-Benchmark-and-Optimize-Project-Context-Endpoint)
- Pull Request Link: [PR #94](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/94)

### Jira Task [SCRUM-126](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-126): Implement k6 Load Testing Framework for Cloud Garage

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-126](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-126)
- Commit Link: [a3eb37b](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/a3eb37b1a7733a0f0b8f026404a38bcc42d64980)
- Pull Request Link: [PR #83](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/83)

### Jira Task [SCRUM-121](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-121): Define Repository Integration Service Docker Configuration

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-121](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-121)
- Commit Link: [01ecb53](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/01ecb5309b58c7d6b5c1b8dae12049125592067a)
- Pull Request Link: [PR #79](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/79)

### Jira Task [SCRUM-115](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-115): Remove Repository Integration Logic from Project Service

- Jira Link: [https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-115](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-115)
- Commit Link: [9f13790](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/9f137900da41e5a8486863515353c2a1052e3eb0)
- Pull Request Link: [PR #80](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/80)

### Next Sprint Steps

- Continue optimizing Project Context endpoint performance based on k6 benchmarking results
- Expand load testing to evaluate service scalability and concurrent request handling
- Support integration of the Repository Integration Service with the Diagnosis Service
- Investigate service-level caching, database query efficiency, and horizontal scaling opportunities

## Mohit Ghimire

### Jira Task [SCRUM-122](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-122): Deploy User Service to Azure Development Environment

- Feature branch: `feature/SCRUM-122-deploy-user-service-azure`
- Squash commit: [4eec3d9](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/4eec3d9fc49a341166b4dd05dbec3d4a3c16205a)
- Pull request: [PR #76](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/76)
- Contribution: Configured the User Service Azure deployment with Terraform and documented AMD64 deployment requirements.

### Jira Task [SCRUM-123](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-123): Deploy Diagnosis Service to Azure Development Environment

- Feature branch: `feature/SCRUM-123-deploy-diagnosis-service-azure`
- Squash commit: [f7521c8](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/f7521c873f365257f4571e2aad43fba0bd9caf32)
- Pull request: [PR #81](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/81)
- Contribution: Configured the Diagnosis Service Azure deployment, isolated its database schema, and set up secrets and internal service authentication.

### Jira Task [SCRUM-130](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-130): Implement Global Frontend Theme and Standardize Typography

- Feature branch: `feature/SCRUM-130-global-frontend-theme-typography`
- Squash commit: [1a81005](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/1a81005f9587ffb05241c883d335b6082cd5fae1)
- Pull request: [PR #89](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/89)
- Contribution: Established shared theme and button styles, standardized dashboard typography, and documented frontend styling conventions.

### Jira Task [SCRUM-131](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-131): Polish Project Details Page UI and Standardize Button Styling

- Feature branch: `feature/SCRUM-131-project-details-ui-polish`
- Squash commit: [dc383b1](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/dc383b170ec2c0c4d7adddab3f26f9931b4ff49a)
- Pull request: [PR #92](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/92)
- Contribution: Polished the Project Details layout and dashboard panels and applied shared button styling to the table form.

### Jira Task [SCRUM-133](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-133): Redesign Diagnosis History Component on Project Details Page

- Feature branch: `feature/SCRUM-133-diagnosis-navigation-simplification`
- Squash commit: [88be832](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/88be8324b71dd67527c5dc42f152bdb7421b50d3)
- Pull request: [PR #96](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/96)
- Contribution: Simplified project diagnosis navigation and the Diagnosis page header, with route and component tests.

### Jira Task [SCRUM-134](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-134): Implement Diagnosis Selection and Navigation Tab

- Feature branch: `feature/SCRUM-134-diagnosis-selection-navigation`
- Squash commit: [7b95013](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/7b95013820e2c4867d3d7ed8471c7644c11a854f)
- Pull request: [PR #97](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/97)
- Contribution: Implemented diagnosis selection and detail navigation, improved sidebar active-route matching, and refined diagnosis history layouts.

### Jira Task [SCRUM-135](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-135): Redesign Diagnosis Details Page for Progressive Information Disclosure

- Feature branch: `feature/SCRUM-135-diagnosis-details-redesign`
- Squash commit: [b6dd1a9](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/b6dd1a9c348d376e0ea7de411fa243775288be8e)
- Pull request: [PR #101](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/101)
- Contribution: Added progressive disclosure to diagnosis details and simplified dashboard recommendation cards.

### Jira Task [SCRUM-91](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-91): Configure Diagnosis Infrastructure for Local and Azure Environments

- Feature branch: `feature/SCRUM-91-diagnosis-service-bus-infrastructure`
- Squash commit: [1d91891](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/1d91891b96d68bb81a1c0237090587044276bceb)
- Pull request: [PR #102](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/102)
- Contribution: Integrated optional Azure Service Bus diagnosis job dispatch and processing, configured a local emulator and Azure infrastructure, and added transport and recovery tests.

### Additional Work After Sprint 3: Azure Deployment Validation

- Branch: `chore/cloud-dev-deployment-validation`
- Squash commit: [fc58f70](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/fc58f705f3dc0d1eed19e2d6f3a7393f571b7dd8)
- Pull request: [PR #108](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/108)
- Contribution: Fixed the Diagnosis Service asynchronous Azure credential dependency and API Gateway Docker packaging, and verified Azure deployment and Gateway tests.

### Final Project Follow-Up and Remaining Improvements

These are remaining project improvements, not commitments to a Sprint 4:

- Complete end-to-end testing of the Diagnosis Service with the deployed backend.
- Verify repository code retrieval and Azure Service Bus job processing.
- Fix backend integration and cloud deployment issues identified during testing.
- Improve frontend consistency and architecture diagram readability.
- Expand regression and integration tests for diagnosis, project configuration, and repository workflows.
- Prepare the application for a reliable final demo.

## Kripa Paudel

### Jira Task [SCRUM-114](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-114): Improve Repository Code Retrieval for Diagnosis

- Feature branch: `feature/SCRUM-114-repository-code-fetch`
- Squash commit: [8c986ea](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/8c986ea574ba882f0a5d27836c03d9be51033b5c)
- Pull request: [PR #78](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/78)
- Contribution: Improved repository code selection, source-coverage reporting, and diagnosis confirmation recovery after timeouts.

### Jira Task [SCRUM-124](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-124): Deploy Repository Integration Service to Azure

- Feature branch: `feature/SCRUM-124-deploy-repository-integration-service`
- Squash commit: [bfdf948](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/bfdf948f318324bc8362cea47aa357ed9f25ad16)
- Pull request: [PR #87](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/87)
- Contribution: Deployed the Repository Integration Service to Azure with PostgreSQL, Key Vault access, health probes, and deployment documentation.

### Jira Task [SCRUM-144](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-144): Standardize Diagnosis Service Error Responses

- Feature branch: `feature/SCRUM-144-error-responses`
- Squash commit: [8adba05](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/8adba05509fb5d714de8f7715ece9e9eac321f99)
- Pull request: [PR #90](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/90)
- Contribution: Standardized Diagnosis Service errors and updated the frontend to display clear field-level validation messages.

### Jira Task [SCRUM-148](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-148): Configure Repository Benchmark Targets for Diagnosis

- Feature branch: `feature/SCRUM-148-benchmark-targets`
- Squash commit: [10886ac](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/10886aca3952e039bd35eaa154ffca39457f2966)
- Pull request: [PR #93](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/93)
- Contribution: Added optional repository benchmark configuration, backend validation, and fixed workload settings for diagnosis runs.

### Jira Task [SCRUM-149](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-149): Track and Clean Up Abandoned Sandbox Resources

- Feature branch: `feature/SCRUM-149-sandbox-cleanup`
- Squash commit: [f5333b1](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/f5333b125d947aa890e4c7c104235b779747436c)
- Pull request: [PR #95](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/95)
- Contribution: Added sandbox ownership tracking, startup reconciliation, and crash-recovery tests; image and temporary-folder discovery remain unfinished.

### Possible Next Sprint Work

- Complete abandoned sandbox image and temporary-folder discovery and improve cleanup to preserve active runs.
- Expand end-to-end diagnosis tests for linked repositories, provider failures, and saved results.
- Validate diagnosis quality and benchmark consistency on more real projects in Azure.

## Himson Chapagain

### Jira Task [SCRUM-125](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-125): Set Up Repository Integration Service CI Pipeline

- Feature branch: `feature/SCRUM-125-repository-integration-service-ci`
- Squash commit: [a3f5fdb](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/a3f5fdbe954aa79cd94aeb40d9a8d0c60a69f35e)
- Pull request: [PR #74](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/74)
- Contribution: Added Bitbucket Pipelines test, lint and build stages for the Repository Integration Service, with shared step definitions and dependency caching.

### Jira Task [SCRUM-116](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-116): Create Repository Integration Service Skeleton

- Feature branch: `feature/SCRUM-116-repository-integration-service-skeleton`
- Squash commit: [99e3da8](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/99e3da8f7258f742ae3dced912216f3d63c8cc5c)
- Pull request: [PR #77](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/77)
- Contribution: Scaffolded the Spring Boot Repository Integration Service with Maven, API versioning, profile configs, ArchUnit layering rules, health probe tests and a service README.

### Jira Task [SCRUM-120](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-120): Define Repository Integration Service Data Models

- Feature branch: `feature/SCRUM-120-repository-integration-service-data-models`
- Squash commit: [cc3b032](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/cc3b03261fec08fa218407b2569ec206100bff9f)
- Pull request: [PR #86](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/86)
- Contribution: Added the Flyway schema, enums and JPA entities for OAuth states, integrations and linked repositories, kept the domain layer independent, and added domain and persistence tests that run in CI with Docker.

### Jira Task [SCRUM-138](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-138): Implement Provider Clients and Token Storage

- Feature branch: `feature/SCRUM-138-provider-clients-token-storage`
- Squash commit: [eb225e5](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/eb225e5a105b4d2203813121791954ca59545704)
- Pull request: [PR #88](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/88)
- Contribution: Built the GitHub and Bitbucket provider clients with OAuth settings, added in-memory and Azure Key Vault credential stores selected per profile, and added a refresher that renews Bitbucket tokens before they expire.

### Jira Task [SCRUM-140](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-140): Serve Internal Repository File Reads

- Feature branch: `feature/SCRUM-140-internal-file-reads`
- Squash commit: [bca967b](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/bca967beed4d039dbf0d992be2e3613bc0ebe5f2)
- Pull request: [PR #99](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/99)
- Contribution: Added secret-protected `/internal` endpoints for linked repositories and file reads with Project Service ownership checks, and moved the Diagnosis Service onto the Repository Integration Service for repository access.

### Jira Task [SCRUM-141](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-141): Route Repository Integrations Through the API Gateway

- Feature branch: `feature/SCRUM-141-gateway-integrations`
- Squash commit: [c564a7d](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/c564a7d2e73225a8e5d78dcf799a7b2526deb110)
- Pull request: [PR #103](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/103)
- Contribution: Pointed the local and cloud API Gateway at the Repository Integration Service, let users link and list repositories without the Project Service, documented the public endpoints, and verified the flow end to end locally.

### Additional Work After Sprint 3: Cloud OAuth Credentials

- Branch: `feature/fix-tokens-for-cloud`
- Squash commit: [43f4661](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/43f4661c0316ca217e0ffd21fdaa943875d86a45)
- Pull request: [PR #106](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/106)
- Contribution: Passed the GitHub and Bitbucket OAuth credentials to the Repository Integration Service in the cloud deployment.


# Sprint 3 Review

## Prajan Manoj Kumar Rekha

### Jira Task [SCRUM-146](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-146): Implement Azure Sandbox Execution for Diagnosis Variants

- Feature branch: `SCRUM-146-Implement-Azure-sandbox-execution-for-diagnosis-variants`
- Squash commit: [0ad46e9](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/0ad46e9eee0445b2a1c8c8d9e3a7976f89f0bfb8)
- Pull request: [PR #91](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/91)
- Contribution: Moved benchmark sandboxes off the Diagnosis Service onto a dedicated Azure VM. The service sends build, start and stop commands over an Azure Storage queue and blobs, and a worker on the VM runs them on its own Docker engine. Each sandbox runs on an isolated network with no route to Azure's identity service, and the service, harness and dependencies get dedicated CPU cores. Added the `terraform-sandbox` stack (VM, storage, network, roles) and end-to-end tests against the real worker.

### Jira Task [SCRUM-14](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-14): View Evidence Behind Bottleneck Diagnosis

- Feature branch: `SCRUM-14-view-evidence-behind-bottleneck-diagnosis`
- Squash commit: [189caf8](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/189caf8dca72b28e02c3a7a77d69a4f8841527ce)
- Pull request: [PR #104](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/104)
- Contribution: Stored the findings each recommendation cites and the code changes each variant made, added an evidence endpoint with its contract schema, and added the evidence panel and finding explanations to the diagnosis page, so a user can see what was measured and why a change was recommended.

### Jira Task [SCRUM-147](https://cs3398-jawa-f26.atlassian.net/browse/SCRUM-147): Provide Repository Archives for Sandbox Benchmarking

- Feature branch: `SCRUM-147-Provide-repository-archives-for-sandbox-benchmarking`
- Squash commit: [7de1640](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/commits/7de164040b6d197fc040366a324f4d3229a6a0a4)
- Pull request: [PR #105](https://bitbucket.org/cs3398-jawa-f26/cloud-garage/pull-requests/105)
- Contribution: Added an ownership-checked archive endpoint to the Repository Integration Service that resolves a branch or tag to one commit and downloads that commit from GitHub or Bitbucket within size limits. Connected it to the sandbox runner, recorded the benchmarked commit with each diagnosis, separated missing credentials, missing repository or ref, and temporary upstream failures, and wired the sandbox settings into the cloud-dev Terraform.

### Additional Work After Sprint 3: Cloud End-to-End Validation

- Branch: `bug-fixes` (pull request to follow)
- Contribution: Deployed the Diagnosis and Repository Integration services to cloud-dev with Terraform, ran the database migrations, and benchmarked a diagnosis end to end on the Azure sandbox VM (the index fix measured at 15.9 ms p95 against a 66.0 ms baseline). Fixed the problems that run exposed:
  - the Diagnosis Service failing to start without `aiohttp`;
  - the remote sandbox backend rejecting the runner's `start()` arguments;
  - the cloud Diagnosis Service lacking access to the sandbox storage account;
  - the User Service timing out on its Redis connection, which blocked sign-in;
  - the Repository Integration Service image failing to build in Azure Container Registry.
