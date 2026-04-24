-- Enable UUID generation
create extension if not exists "pgcrypto";

-- ─────────────────────────────────────────────
-- profiles
-- work_experience and projects stored as JSONB arrays of objects.
-- The Playwright script loops over each array item, clicking "Add" and filling the sub-form.
-- ─────────────────────────────────────────────
create table if not exists profiles (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  email text not null,
  phone text,
  location_city text,
  location_state text,
  location_country text,
  linkedin_url text,
  github_url text,
  portfolio_url text,
  work_authorization text default 'citizen',
  -- Array of objects: [{company, title, start_date, end_date, duration, description, technologies[]}]
  work_experience jsonb default '[]'::jsonb,
  -- Array of objects: [{name, description, url, technologies[], duration}]
  projects jsonb default '[]'::jsonb,
  created_at timestamptz default now()
);

-- ─────────────────────────────────────────────
-- education  (separate rows, one per degree)
-- ─────────────────────────────────────────────
create table if not exists education (
  id uuid primary key default gen_random_uuid(),
  profile_id uuid not null references profiles(id) on delete cascade,
  institution text not null,
  degree text not null,
  field text,
  start_year int,
  end_year int,
  gpa numeric(3,2)
);

-- ─────────────────────────────────────────────
-- skills
-- ─────────────────────────────────────────────
create table if not exists skills (
  id uuid primary key default gen_random_uuid(),
  profile_id uuid not null references profiles(id) on delete cascade,
  name text not null,
  category text default 'language',  -- language | framework | tool | soft
  years_experience int
);

-- ─────────────────────────────────────────────
-- achievements / certifications / awards
-- ─────────────────────────────────────────────
create table if not exists achievements (
  id uuid primary key default gen_random_uuid(),
  profile_id uuid not null references profiles(id) on delete cascade,
  title text not null,
  issuer text,
  issued_date date,
  description text
);

-- ─────────────────────────────────────────────
-- form_scripts  (Playwright script registry)
-- ─────────────────────────────────────────────
create table if not exists form_scripts (
  id uuid primary key default gen_random_uuid(),
  platform text not null,          -- greenhouse | workday | lever
  url_pattern text not null,       -- e.g. *.greenhouse.io/*
  script_code text not null,       -- full Playwright Python fill_form() function
  field_map jsonb not null default '{}'::jsonb,  -- {field_name: "data_key"}
  version int not null default 1,
  created_at timestamptz default now(),
  updated_at timestamptz default now(),
  unique(platform)
);

-- ─────────────────────────────────────────────
-- fill_runs  (audit log)
-- ─────────────────────────────────────────────
create table if not exists fill_runs (
  id uuid primary key default gen_random_uuid(),
  profile_id uuid references profiles(id) on delete set null,
  platform text,
  job_url text not null,
  status text not null default 'pending',  -- pending | running | completed | failed
  result jsonb default '{}'::jsonb,
  screenshot_url text,
  created_at timestamptz default now()
);

-- Indexes
create index if not exists idx_education_profile on education(profile_id);
create index if not exists idx_skills_profile on skills(profile_id);
create index if not exists idx_achievements_profile on achievements(profile_id);
create index if not exists idx_fill_runs_profile on fill_runs(profile_id);
create index if not exists idx_form_scripts_platform on form_scripts(platform);
