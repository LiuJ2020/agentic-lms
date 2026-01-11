# Frappe Learning (LMS) - Repository Catalog

**Version:** December 2024
**Repository:** Educational AI-Enhanced Learning Management System
**Framework:** Frappe Framework with Vue.js Frontend
**License:** GNU Affero General Public License v3.0

---

## Table of Contents

1. [Overview](#overview)
2. [Repository Structure](#repository-structure)
3. [Backend Architecture](#backend-architecture)
4. [Frontend Architecture](#frontend-architecture)
5. [AI Agent System](#ai-agent-system)
6. [Documentation Files](#documentation-files)
7. [Development Tools](#development-tools)
8. [Data Models (DocTypes)](#data-models-doctypes)
9. [Key Features](#key-features)

---

## Overview

Frappe Learning is an open-source Learning Management System designed for ease of use and structured content delivery. This repository contains both the backend (Python/Frappe) and frontend (Vue.js) components, enhanced with AI-powered conversational agents for personalized learning experiences.

**Key Technologies:**
- Backend: Frappe Framework (Python)
- Frontend: Vue 3 + Vite + Frappe UI
- AI: LangGraph + OpenAI GPT-4o-mini
- Testing: Cypress (E2E), Python unittest
- Code Quality: Ruff, ESLint, Prettier, Pre-commit hooks

---

## Repository Structure

```
lms/
├── .github/                    # GitHub workflows and issue templates
├── .vscode/                    # VS Code settings
├── cypress/                    # E2E test suite
│   ├── e2e/                   # Test specifications
│   ├── fixtures/              # Test data
│   └── support/               # Test helpers
├── docker/                     # Docker configuration files
├── frontend/                   # Vue.js frontend application
│   ├── public/                # Static assets
│   ├── src/                   # Source code
│   │   ├── assets/           # Images, fonts, icons
│   │   ├── components/       # Vue components
│   │   ├── pages/            # Page components (routes)
│   │   ├── stores/           # Pinia state management
│   │   ├── styles/           # Global styles
│   │   └── utils/            # Utility functions
│   ├── package.json          # Frontend dependencies
│   └── vite.config.js        # Vite build configuration
├── lms/                        # Backend Python module
│   ├── fixtures/              # Database fixtures
│   ├── job/                   # Background jobs
│   ├── lms/                   # Core LMS module
│   │   ├── agents/           # AI agent implementations
│   │   ├── dashboard_chart/  # Analytics charts
│   │   ├── doctype/          # Database models (~80 DocTypes)
│   │   ├── notification/     # Notification system
│   │   ├── page/             # Custom desk pages
│   │   ├── print_format/     # Document print templates
│   │   ├── report/           # Data reports
│   │   ├── web_form/         # Public web forms
│   │   ├── web_template/     # Website templates
│   │   ├── widgets/          # Custom widgets
│   │   ├── workspace/        # Desk workspace configs
│   │   ├── api.py            # API endpoints (whitelisted)
│   │   ├── hooks.py          # Frappe app hooks
│   │   ├── page_renderers.py # Custom page rendering
│   │   ├── payments.py       # Payment integration
│   │   ├── plugins.py        # Markdown macros
│   │   ├── telemetry.py      # Usage tracking
│   │   ├── user.py           # User management
│   │   ├── utils.py          # Core utilities (64KB)
│   │   └── widgets.py        # UI widgets
│   ├── locale/                # Translations
│   ├── overrides/             # Frappe overrides
│   ├── patches/               # Database migration patches
│   ├── public/                # Compiled frontend assets
│   ├── templates/             # Jinja templates
│   ├── translations/          # Translation files
│   └── www/                   # Web routes
├── node_modules/              # Root npm dependencies
├── package.json               # Root package configuration
├── pyproject.toml             # Python project configuration
├── setup.py                   # Python package setup
└── [Documentation Files]      # See Documentation section
```

---

## Backend Architecture

### Core Module Structure (`lms/lms/`)

#### 1. **API Layer** ([api.py](lms/lms/api.py))
   - **Purpose:** Exposes whitelisted methods callable from frontend
   - **Key Endpoints:**
     - Course enrollment and progress tracking
     - Quiz and assignment submission
     - Certificate generation and verification
     - Chat session management
     - User profile operations
   - **Authentication:** Frappe session-based with role permissions

#### 2. **Hooks System** ([hooks.py](lms/lms/hooks.py))
   - **App Configuration:** Metadata, dependencies, versioning
   - **Scheduled Tasks:**
     - Hourly: Certificate processing, batch updates
     - Daily: Email notifications, cleanup jobs
     - Weekly: Analytics aggregation
   - **Document Events:** Validation, lifecycle hooks
   - **Web Routes:** URL routing rules (`/lms/*` → Vue SPA)
   - **Jinja Methods:** Template functions for server-side rendering

#### 3. **Utilities** ([utils.py](lms/lms/utils.py))
   - **Size:** ~64KB of core functionality
   - **Functions:**
     - Permission checks (instructor, moderator, student roles)
     - Progress calculation algorithms
     - Email notification templates
     - Data validation helpers
     - Course structure traversal

#### 4. **Payment Integration** ([payments.py](lms/lms/payments.py))
   - **Provider:** Razorpay integration
   - **Features:** Course purchases, batch enrollments, subscriptions

#### 5. **Page Rendering** ([page_renderers.py](lms/lms/page_renderers.py))
   - **SCORM Support:** Custom rendering for SCORM packages
   - **Dynamic Content:** Context-aware page generation

#### 6. **Plugins System** ([plugins.py](lms/lms/plugins.py))
   - **Markdown Macros:** Custom syntax for lesson content
   - **Examples:**
     - `{{ Quiz("quiz-id") }}` → Embedded quiz
     - `{{ Assignment("assignment-id") }}` → Assignment widget
     - `{{ Video("url") }}` → Video player

---

## Frontend Architecture

### Vue.js Application (`frontend/src/`)

#### Directory Organization

**Pages (`pages/`)** - 36+ Vue page components:
- **Course Management:**
  - `Courses.vue` - Course listing
  - `CourseDetail.vue` - Course overview
  - `CourseForm.vue` - Course creation/editing
  - `Lesson.vue` - Lesson viewer
  - `LessonForm.vue` - Lesson editor

- **Batch Management:**
  - `Batches.vue` - Batch listing
  - `Batch.vue` - Batch detail
  - `BatchForm.vue` - Batch creation
  - `BatchDetail.vue` - Extended batch view

- **Assessments:**
  - `Assignments.vue` - Assignment listing
  - `AssignmentSubmission.vue` - Submit assignment
  - `AssignmentSubmissionList.vue` - View submissions
  - Quiz components (embedded)

- **User Management:**
  - `Profile/` - User profile pages
  - `Settings/` - User settings
  - `Notifications.vue` - Notification center

- **Programs & Exercises:**
  - `Programs/` - Program pages
  - `ProgrammingExercises/` - Code exercise interface

- **Administrative:**
  - `Jobs.vue`, `JobDetail.vue`, `JobForm.vue` - Job board
  - `CertifiedParticipants.vue` - Certificate management
  - `CourseCertification.vue` - Certification workflow

**Components (`components/`)** - 50+ reusable components:
- **Layout:**
  - `DesktopLayout.vue`, `MobileLayout.vue`, `NoSidebarLayout.vue`
  - `AppSidebar.vue`, `SidebarLink.vue`

- **Course Display:**
  - `CourseCard.vue`, `CourseCardOverlay.vue`
  - `CourseOutline.vue`, `CourseInstructors.vue`, `CourseReviews.vue`
  - `LessonContent.vue`, `LessonHelp.vue`
  - `RelatedCourses.vue`

- **Batch Display:**
  - `BatchCard.vue`, `BatchOverlay.vue`
  - `BatchDashboard.vue`, `BatchStudents.vue`, `BatchCourses.vue`
  - `BatchFeedback.vue`

- **Assessments:**
  - `Quiz.vue`, `QuizBlock.vue`
  - `Assignment.vue`, `AssessmentPlugin.vue`

- **Media & Content:**
  - `VideoBlock.vue`, `AudioBlock.vue`
  - `UnsplashImageBrowser.vue`, `UploadPlugin.vue`

- **Communication:**
  - `Chat/` - Chat interface components
  - `Discussions.vue`, `DiscussionReplies.vue`
  - `LiveClass.vue`

- **User Interface:**
  - `UserAvatar.vue`, `UserDropdown.vue`
  - `EmptyState.vue`, `NoPermission.vue`, `NotPermitted.vue`
  - `ProgressBar.vue`, `StudentHeatmap.vue`
  - `Tags.vue`, `Apps.vue`

- **Administrative:**
  - `CreateOutline.vue` - Course outline builder
  - `CertificationLinks.vue` - Certificate links
  - `UpcomingEvaluations.vue` - Evaluation schedule
  - `JobCard.vue` - Job posting card

- **Modals (`Modals/`):**
  - Various modal dialogs for actions

- **Controls (`Controls/`):**
  - Custom form controls

- **Notes (`Notes/`):**
  - Note-taking components

- **Settings (`Settings/`):**
  - Settings UI components

- **Icons (`Icons/`):**
  - Custom icon components

**State Management (`stores/`):**
- Pinia stores for global state
- Session management
- User preferences
- Course data caching

**Utilities (`utils/`):**
- API client functions
- Date/time formatting
- Validation helpers
- Route guards
- Telemetry tracking

**Router (`router.js`):**
- Vue Router configuration
- Base path: `/lms`
- Route guards for authentication
- Nested routes for hierarchical content

---

## AI Agent System

### Architecture Overview

The system implements an extensible multi-agent architecture for personalized learning assistance, located in `lms/lms/agents/`.

### Agent Components

#### 1. **Base Agent** ([base_agent.py](lms/lms/agents/base_agent.py))
   - **Abstract Class:** Foundation for all agents
   - **Key Methods:**
     - `get_context(user, session_data) → dict` - Context retrieval
     - `process(message, context) → str` - Message processing
   - **Registry Pattern:** `AgentRegistry` for agent management

#### 2. **Chat Agent** ([chat_agent.py](lms/lms/agents/chat_agent.py))
   - **Role:** Main conversational orchestrator
   - **Features:**
     - Context aggregation from registered agents
     - LLM integration (GPT-4o-mini)
     - Conversation history management
     - Personalized responses
   - **Sub-Agents:**
     - `CourseContentAgent` - Course enrollment and progress
     - `StudentKnowledgeAgent` - Knowledge state tracking

#### 3. **LangGraph Agent** ([langgraph_agent.py](lms/lms/agents/langgraph_agent.py))
   - **Purpose:** Workflow orchestration using state machines
   - **State Machine Workflow:**
     ```
     gather_course_context → gather_knowledge_context → generate_response
     ```
   - **State Structure:**
     - Messages history
     - User identifier
     - Course context dictionary
     - Knowledge context dictionary
     - Next action indicator
   - **Benefits:** Structured conversation flow, context isolation

#### 4. **Knowledge Assessment Agent** ([knowledge_assessment_agent.py](lms/lms/agents/knowledge_assessment_agent.py))
   - **Purpose:** Analyze conversations to assess student understanding
   - **Process:**
     1. Receive conversation transcript + chapter info
     2. Call LLM with assessment prompt (temperature=0.3)
     3. Parse structured JSON response
     4. Update LMS Knowledge State
   - **Assessment Output:**
     - Understanding level (6-tier scale)
     - Confidence score (0-100%)
     - Evidence from conversation
     - Knowledge gaps identified
     - Recommended actions
     - Intervention priority (0-10)
   - **Integration:** Updates knowledge graph after each conversation

#### 5. **Content Creation Agent** ([content_creation_agent.py](lms/lms/agents/content_creation_agent.py))
   - **Purpose:** Generate LMS content via natural language
   - **Capabilities:**
     - Create courses with chapters and lessons
     - Generate quizzes and assignments
     - Build complete course structures
   - **Intent Detection:** Two-phase (keywords + LLM)
   - **Workflow:**
     1. Detect creation intent
     2. Generate content structure (LLM)
     3. Present preview for confirmation
     4. Create Frappe DocTypes on approval
   - **Permission Control:** Requires instructor/moderator role

#### 6. **LLM Client** ([llm_client.py](lms/lms/agents/llm_client.py))
   - **Purpose:** Unified OpenAI API interface
   - **Features:**
     - API key management
     - Environment variable loading
     - Chat completion wrapper
     - Error handling

---

## Documentation Files

### AI Implementation Docs
- **[AI_CHATBOT_IMPLEMENTATION.md](AI_CHATBOT_IMPLEMENTATION.md)** (13KB)
  - Comprehensive chatbot architecture guide
  - Database schema for chat sessions
  - API endpoint documentation
  - Integration instructions

- **[LANGGRAPH_INTEGRATION.md](LANGGRAPH_INTEGRATION.md)** (15KB)
  - LangGraph state machine implementation
  - Workflow design patterns
  - Context gathering strategies
  - System prompt engineering

- **[LANGGRAPH_QUICK_START.md](LANGGRAPH_QUICK_START.md)** (7KB)
  - Quick setup guide for LangGraph agent
  - Usage examples
  - Configuration options

- **[COURSE_CONTEXT_AGENT.md](COURSE_CONTEXT_AGENT.md)** (9KB)
  - CourseContentAgent implementation details
  - Context structure documentation
  - Debugging guide

- **[DEBUGGING_COURSE_CONTEXT.md](DEBUGGING_COURSE_CONTEXT.md)** (9KB)
  - Troubleshooting course context issues
  - Logging strategies
  - Common pitfalls

### Feature Documentation
- **[CHAT_EDIT_DELETE_FEATURE.md](CHAT_EDIT_DELETE_FEATURE.md)** (8KB)
  - Chat message editing and deletion
  - Implementation details
  - API specifications

- **[CONVERSATION_UPDATE_GUIDE.md](CONVERSATION_UPDATE_GUIDE.md)** (12KB)
  - Conversation management
  - Update workflows
  - Best practices

- **[CONVERSATION_UPDATE_CONSOLE.md](CONVERSATION_UPDATE_CONSOLE.md)** (8KB)
  - Console-based conversation updates
  - Script usage
  - Examples

- **[CONVERSATION_SCRIPT_CHEATSHEET.md](CONVERSATION_SCRIPT_CHEATSHEET.md)** (2KB)
  - Quick reference for conversation scripts
  - Command syntax

### Setup Documentation
- **[README.md](README.md)** (7KB)
  - Project overview
  - Key features
  - Production and development setup
  - Screenshots

- **[bench-installation.md](bench-installation.md)** (10KB)
  - Frappe Bench installation guide
  - Step-by-step setup
  - Troubleshooting

- **[docker-installation.md](docker-installation.md)** (739B)
  - Docker setup instructions
  - Quick start

### Contributing & Security
- **[Contribution.md](Contribution.md)** (587B)
  - Contribution guidelines
  - Code of conduct

- **[SECURITY.md](SECURITY.md)** (340B)
  - Security policy
  - Vulnerability reporting

---

## Development Tools

### Configuration Files

#### Python/Backend
- **pyproject.toml** - Python dependencies, Ruff configuration
- **setup.py** - Package installation configuration
- **.flake8** - Legacy linter config (migrating to Ruff)
- **.pre-commit-config.yaml** - Git hooks for code quality
  - Ruff (Python linting + formatting)
  - ESLint + Prettier (JavaScript/Vue)
  - Commitlint (commit message format)
  - Trailing whitespace removal
  - YAML/JSON validation

#### JavaScript/Frontend
- **package.json** (root) - Yarn workspace configuration
- **frontend/package.json** - Frontend dependencies
  - Vue 3 ecosystem
  - Vite build tool
  - Frappe UI components
  - TailwindCSS
- **frontend/vite.config.js** - Vite build settings
- **.eslintrc** - ESLint rules for JavaScript/Vue
- **frontend/.prettierrc.json** - Prettier formatting
- **.editorconfig** - Editor configuration

#### Testing
- **cypress.config.js** - Cypress E2E test configuration
- **cypress/** - Test suite
  - **e2e/** - Test specifications
  - **fixtures/** - Test data
  - **support/** - Helper functions

#### Git & CI/CD
- **.github/workflows/** - GitHub Actions
  - Automated testing
  - Linting on PR
  - Release automation
- **commitlint.config.js** - Semantic commit enforcement
- **.releaserc** - Semantic release configuration

#### Development Scripts
- **update_conversation.py** (14KB)
  - Conversation database update utility
  - Migration scripts

- **update_conversation_simple.py** (8KB)
  - Simplified conversation update
  - Example usage

- **example_conversation.json** (3KB)
  - Sample conversation data
  - Testing fixture

---

## Data Models (DocTypes)

The system contains approximately **80 DocTypes** in `lms/lms/doctype/`. Key categories:

### Core Learning Models
- **LMS Course** - Course definition
- **Course Chapter** - Chapter organization
- **Course Lesson** - Individual lessons
- **LMS Enrollment** - Student course enrollments
- **LMS Program** - Program grouping courses

### Assessment Models
- **LMS Quiz** - Quiz definitions
- **LMS Question** - Quiz questions
- **LMS Option** - Answer options
- **LMS Quiz Question** - Question-quiz linking
- **LMS Assignment** - Assignment definitions
- **LMS Assessment** - General assessments
- **LMS Exercise** - Programming exercises
- **Exercise Submission** - Code submissions
- **LMS Test Case** - Test cases for exercises
- **LMS Test Case Submission** - Test execution results

### Batch & Live Learning
- **LMS Batch** - Student cohorts
- **LMS Batch Enrollment** - Batch memberships
- **LMS Live Class** - Scheduled live sessions
- **LMS Live Class Participant** - Attendance tracking
- **Cohort Subgroup** - Batch subdivisions
- **Cohort Mentor** - Mentor assignments
- **Cohort Web Page** - Batch custom pages
- **Scheduled Flow** - Automated batch workflows

### Certification & Evaluation
- **LMS Certificate** - Certificate templates
- **LMS Certificate Evaluation** - Certificate approval
- **Certification** - Issued certificates
- **LMS Certificate Request** - Student requests
- **Certified Participants** - Certificate records
- **Evaluator Schedule** - Evaluation assignments

### Communication & Engagement
- **LMS Chat Session** - AI chat sessions
- **LMS Chat Message** - Chat message records
- **Discussion Topic** - Forum discussions
- **Discussion Reply** - Forum responses
- **LMS Announcement** - Course announcements

### User & Profile
- **User Profile** - Extended user data
- **User Skill** - Skill tracking
- **Skills** - Skill definitions
- **Education Detail** - Educational background
- **Preferred Function** - User preferences
- **LMS Badge** - Achievement badges

### Knowledge Graph (NEW)
- **LMS Knowledge State** - Student understanding tracking
  - Fields:
    - `member` - Student user
    - `course` - Course identifier
    - `chapter` - Chapter being assessed
    - `understanding_level` - 6-tier scale
    - `confidence_score` - Assessment confidence (%)
    - `assessment_count` - Number of assessments
    - `improvement_trend` - Trend direction
    - `last_assessed` - Timestamp
    - `assessment_notes` - JSON history (last 20)
    - `conversation_samples` - Conversation excerpts
    - `recommended_actions` - Guidance text
    - `intervention_priority` - Urgency score (0-10)
  - Auto-naming: `KS-{YYYY}-{#####}`
  - Unique constraint: One record per member-chapter

### Content & Organization
- **LMS Category** - Course categorization
- **LMS Source** - Content sources
- **LMS Tag** - Tagging system
- **Related Courses** - Course relationships
- **Lesson Reference** - Cross-lesson links
- **Course Chapter Reference** - Chapter ordering

### Mentorship & Support
- **LMS Mentor** - Mentor profiles
- **LMS Mentor Request** - Mentorship requests
- **Mentor Mapping** - Mentor assignments

### Payments & Business
- **LMS Payment** - Payment records
- **LMS Course Interest** - Lead tracking

### Integration
- **Zoom Settings** - Zoom API configuration
- **LMS Zoom Settings** - Per-course Zoom config

### Miscellaneous
- **Cohort Join Request** - Batch join requests
- **Job Opportunity** - Job board postings

---

## Key Features

### 1. Structured Learning
- **3-Level Hierarchy:** Course → Chapter → Lesson
- **Progress Tracking:** Automatic completion tracking
- **Prerequisites:** Lesson dependencies
- **Bookmarking:** Resume where left off

### 2. Live Classes
- **Zoom Integration:** Direct integration with Zoom API
- **Batch Scheduling:** Schedule classes for batches
- **Attendance Tracking:** Participant records
- **Recording Access:** Post-class materials

### 3. Assessments
- **Quiz Types:**
  - Single-choice questions
  - Multiple-choice questions
  - Open-ended questions
  - Auto-grading for objective questions
- **Assignments:**
  - PDF/document submissions
  - Instructor review and grading
  - Feedback system
- **Programming Exercises:**
  - Code execution environment
  - Test case validation
  - Real-time feedback

### 4. Certification
- **Template System:** Customizable certificate templates
- **Automated Generation:** Batch certificate creation
- **Evaluation Workflow:** Approval process
- **Public Verification:** Certificate ID lookup
- **PDF Export:** Downloadable certificates

### 5. AI-Powered Learning Assistant
- **Conversational AI:** Natural language interaction
- **Context-Aware:** Knows student's courses and progress
- **Knowledge Assessment:** Automatic understanding evaluation
- **Personalized Guidance:** Tailored recommendations
- **Content Creation:** AI-assisted course generation
- **Multi-Agent System:** Specialized agents for different tasks

### 6. Knowledge Graph & Analytics
- **Student Understanding Tracking:** Chapter-level assessment
- **Trend Analysis:** Improvement/decline detection
- **Intervention Alerts:** Priority-based notifications
- **Historical Data:** 20 assessment retention
- **Confidence Scoring:** Assessment reliability metrics

### 7. Batch Management
- **Cohort System:** Group students by course and duration
- **Enrollment Workflows:** Manual and automated enrollment
- **Subgroups:** Further subdivide batches
- **Mentor Assignment:** Per-batch mentors
- **Custom Batch Pages:** Branded batch experiences

### 8. Community Features
- **Discussion Forums:** Per-course discussions
- **Announcements:** Broadcast to enrolled students
- **Peer Interaction:** Student-to-student communication
- **Live Chat:** Real-time messaging

### 9. Content Management
- **Markdown Support:** Rich text lessons
- **Macro System:** Embed quizzes, videos, assignments
- **Media Handling:** Video, audio, images
- **Unsplash Integration:** Free stock images
- **SCORM Support:** Import SCORM packages

### 10. User Management
- **Role-Based Access:** Student, Instructor, Moderator, Evaluator
- **Skill Tracking:** User competency profiles
- **Badge System:** Achievement recognition
- **Profile Customization:** User preferences

### 11. Payment Integration
- **Razorpay:** Payment gateway integration
- **Course Purchases:** Paid course support
- **Batch Fees:** Batch enrollment payments
- **Billing History:** Transaction records

### 12. Reporting & Analytics
- **Student Progress Reports:** Individual and cohort-level
- **Assessment Analytics:** Quiz and assignment statistics
- **Certificate Reports:** Certification tracking
- **Custom Reports:** Configurable data views
- **Dashboard Charts:** Visual analytics

---

## Additional Resources

### External Links
- **Website:** [frappe.io/learning](https://frappe.io/learning)
- **Documentation:** [docs.frappe.io/learning](https://docs.frappe.io/learning)
- **Telegram Group:** [t.me/frappelms](https://t.me/frappelms)
- **Discussion Forum:** [discuss.frappe.io/c/lms/70](https://discuss.frappe.io/c/lms/70)
- **YouTube:** [Frappe Learning Channel](https://www.youtube.com/channel/UCn3bV5kx77HsVwtnlCeEi_A)
- **GitHub:** [frappe/lms](https://github.com/frappe/lms)

### Deployment Options
- **Frappe Cloud:** Managed hosting platform
- **Self-Hosted:** Docker or Bench installation
- **Development:** Local Bench setup

---

## File Statistics

- **Backend Python Files:** 200+ files in `lms/`
- **Frontend Vue Components:** 90+ components
- **DocTypes:** ~80 database models
- **API Endpoints:** 50+ whitelisted methods
- **Page Routes:** 36+ frontend pages
- **Documentation Files:** 15 markdown files
- **Total Lines of Code:** ~50,000+ (estimated)

---

## Version Control

- **Main Branch:** `develop` (not `main`)
- **Commit Convention:** Semantic commits (enforced by commitlint)
- **CI/CD:** GitHub Actions for testing and deployment
- **Pre-commit Hooks:** Automated code quality checks

---

## License

GNU Affero General Public License v3.0 - See [license.txt](license.txt)

---

## Contact & Support

For issues, feature requests, or contributions, please use:
- GitHub Issues
- Discussion Forum
- Telegram Community

---

*This catalog was generated on December 8, 2024. For the most up-to-date information, please refer to the repository's README.md and official documentation.*
