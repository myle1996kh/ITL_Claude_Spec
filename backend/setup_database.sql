-- PostgreSQL Database Setup for AgentHub
-- Run this script as postgres superuser after installing PostgreSQL

-- Create database user
CREATE USER agenthub WITH PASSWORD '123456';

-- Create database
CREATE DATABASE agenthub OWNER agenthub;

-- Grant privileges
GRANT ALL PRIVILEGES ON DATABASE agenthub TO agenthub;

-- Connect to agenthub database (you'll need to run '\c agenthub' in psql before the next commands)
\c agenthub

-- Grant schema privileges
GRANT ALL ON SCHEMA public TO agenthub;

-- Enable UUID extension (required for gen_random_uuid())
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Verify setup
SELECT version();
SELECT current_database();
SELECT current_user;
