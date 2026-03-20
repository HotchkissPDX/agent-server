# Junie CLI Agent Server

This project runs a very simple server that listents for requests coming in via API requests to the `/webhook` path. The API recieves structured JSON for a coding task. The coding task is delegated to the Junie CLI asynchronously in brave mode. 

Before running this project, isolate and configure the environment to protect your system and existing environment secrets from Junie's brave mode. Configure the environment with exact access to ensure Junie does not act beyond its intended scope.

Best practice would be to run this project on a VM, in a Docker Image, or in a dedicated instance on the cloud.

## Prerequisites
- Python3
- Pip
- Univorn & FastApi

## Configuration
- Copy .env.example into .env
- Set values in .env:
  - JUNIE_API_KEY: generated at https://junie.jetbrains.com/cli
  - REPO_PATH: path to the repo in which Junie CLI should code
  - LOG_FILE: path to the log file for the server

Agents rely on documentation! Junie CLI will read from `AGENTS.md` by default. Junie will look for this file, along with `skills/` in `.junie/` at the REPO_PATH root. Ensure Junie understands how to effectively complete a JIRA task end-to-end, including branching in git, following code standards, testing, creating PRs, etc. using these documentation tools.

## Running the Server
uvicorn server:app --host 0.0.0.0 --port 3000

Add the --reload option to dynamically update the server with code changes