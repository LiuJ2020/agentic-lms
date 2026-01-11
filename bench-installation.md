# Complete Frappe LMS Installation Guide

This guide provides comprehensive instructions for setting up the Frappe LMS from scratch, including all prerequisites and the complete Frappe ecosystem.

## Table of Contents

- [System Requirements](#system-requirements)
- [Prerequisites Installation](#prerequisites-installation)
- [Frappe Bench Setup](#frappe-bench-setup)
- [LMS App Installation](#lms-app-installation)
- [Frontend Development Setup](#frontend-development-setup)
- [Running the Application](#running-the-application)
- [Troubleshooting](#troubleshooting)

## System Requirements

- **Operating System**: Ubuntu 20.04+, macOS 10.15+, or Debian-based Linux
- **RAM**: Minimum 4GB (8GB recommended)
- **Disk Space**: At least 10GB free
- **Internet Connection**: Required for downloading dependencies

## Prerequisites Installation

### 1. Install System Dependencies

#### For Ubuntu/Debian:

```bash
# Update package lists
sudo apt-get update

# Install Python and development tools
sudo apt-get install -y \
    python3.10 python3.10-dev python3.10-venv \
    python3-pip python3-setuptools \
    build-essential libffi-dev libssl-dev

# Install database and cache
sudo apt-get install -y \
    mariadb-server mariadb-client \
    redis-server

# Install Node.js (via NodeSource)
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt-get install -y nodejs

# Install yarn
sudo npm install -g yarn

# Install wkhtmltopdf (for PDF generation)
sudo apt-get install -y wkhtmltopdf

# Install git
sudo apt-get install -y git
```

#### For macOS:

```bash
# Install Homebrew (if not already installed)
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Install Python 3.10
brew install python@3.10

# Install MariaDB
brew install mariadb
brew services start mariadb

# Install Redis
brew install redis
brew services start redis

# Install Node.js 18
brew install node@18
brew link node@18

# Install yarn
npm install -g yarn

# Install wkhtmltopdf
brew install --cask wkhtmltopdf

# Ensure git is installed
brew install git
```

### 2. Configure MariaDB

```bash
# Start MariaDB service (Ubuntu/Debian)
sudo service mysql start

# Or for macOS (if not using brew services)
mysql.server start

# Run MySQL secure installation
sudo mysql_secure_installation
```

During the secure installation:
- Set a root password (remember this!)
- Remove anonymous users: Y
- Disallow root login remotely: Y
- Remove test database: Y
- Reload privilege tables: Y

**Configure MariaDB for Frappe:**

```bash
# Edit MariaDB configuration
# Ubuntu/Debian: /etc/mysql/mariadb.conf.d/50-server.cnf
# macOS: /usr/local/etc/my.cnf or /opt/homebrew/etc/my.cnf

# Add the following under [mysqld] section:
[mysqld]
character-set-client-handshake = FALSE
character-set-server = utf8mb4
collation-server = utf8mb4_unicode_ci

[mysql]
default-character-set = utf8mb4
```

Restart MariaDB after configuration:

```bash
# Ubuntu/Debian
sudo service mysql restart

# macOS
brew services restart mariadb
# or
mysql.server restart
```

### 3. Install Frappe Bench CLI

```bash
# Install frappe-bench using pip
sudo pip3 install frappe-bench

# Or without sudo if you have user pip directory in PATH
pip3 install --user frappe-bench

# Verify installation
bench --version
```

## Frappe Bench Setup

### 1. Initialize a New Bench

```bash
# Create a new bench (this will take several minutes)
bench init frappe-bench --frappe-branch version-15

# Change into the bench directory
cd frappe-bench
```

The initialization process will:
- Create a Python virtual environment
- Install Frappe framework
- Install Node.js dependencies
- Set up the directory structure

### 2. Create a New Site

```bash
# Create a site named 'lms.test'
# You'll be prompted for MariaDB root password
bench new-site lms.test

# Set administrator password when prompted
```

If you encounter database permission issues:

```bash
# Create a MariaDB user for Frappe manually
sudo mysql -u root -p

# In MySQL prompt:
CREATE USER 'frappe'@'localhost' IDENTIFIED BY 'your_password';
GRANT ALL PRIVILEGES ON *.* TO 'frappe'@'localhost' WITH GRANT OPTION;
FLUSH PRIVILEGES;
EXIT;

# Then update site_config.json with database credentials
```

### 3. Set the Site as Current

```bash
# Set lms.test as the default site
bench use lms.test
```

## LMS App Installation

### 1. Fork and Get the LMS App

```bash
# Fork the repository on GitHub first
# https://github.com/frappe/lms

# Get the app from your fork
bench get-app https://github.com/YOUR_USERNAME/lms.git

# Or get from the official repository
bench get-app https://github.com/frappe/lms.git
```

### 2. Install LMS App on Site

```bash
# Install the LMS app on your site
bench --site lms.test install-app lms

# This will:
# - Install app dependencies
# - Run database migrations
# - Set up app configuration
```

### 3. Map Site to Localhost

```bash
# Add site to /etc/hosts
bench --site lms.test add-to-hosts

# This allows you to access the site at http://lms.test:8000
```

## Frontend Development Setup

The LMS uses a Vue.js frontend that requires additional setup for development.

### 1. Install Frontend Dependencies

```bash
# Navigate to the LMS app directory
cd apps/lms

# Install Node.js dependencies
yarn install

# Return to bench directory
cd ../..
```

### 2. Build Frontend Assets

```bash
# Build production assets
cd apps/lms
yarn build

# Or for development with hot reload
yarn dev
```

## Running the Application

### 1. Start the Bench

```bash
# From frappe-bench directory
bench start
```

This starts multiple processes:
- **web**: Frappe web server (port 8000)
- **socketio**: Real-time communication server
- **redis_cache**: Redis cache server
- **redis_queue**: Redis queue server
- **watch**: Asset watcher (if in developer mode)
- **schedule**: Background job scheduler
- **worker**: Background job worker

### 2. Access the Application

Open your browser and navigate to:
- **LMS Frontend**: [http://lms.test:8000/lms](http://lms.test:8000/lms)
- **Frappe Desk**: [http://lms.test:8000](http://lms.test:8000)

**Default Login Credentials:**
- Username: Administrator
- Password: (the password you set during site creation)

### 3. Development Mode

For frontend development with hot module replacement:

```bash
# Terminal 1: Start bench
bench start

# Terminal 2: Start frontend dev server
cd apps/lms
yarn dev
```

## Configuration

### Enable Developer Mode

```bash
# Enable developer mode for the site
bench --site lms.test set-config developer_mode 1

# Restart bench after enabling
bench restart
```

### Configure OpenAI API (for AI features)

```bash
# Set OpenAI API key in site config
bench --site lms.test set-config openai_api_key "your-api-key-here"

# Or add to apps/lms/.env file:
echo "OPENAI_API_KEY=your-api-key-here" > apps/lms/.env
```

### Setup SMTP for Email (Optional)

```bash
# Configure email settings
bench --site lms.test set-config mail_server "smtp.gmail.com"
bench --site lms.test set-config mail_port 587
bench --site lms.test set-config use_tls 1
bench --site lms.test set-config mail_login "your-email@gmail.com"
bench --site lms.test set-config mail_password "your-app-password"
```

## Troubleshooting

### Common Issues and Solutions

#### Port Already in Use

```bash
# Kill processes using port 8000
sudo lsof -ti:8000 | xargs kill -9

# Or change the port
bench set-config http_port 9000
```

#### Database Connection Issues

```bash
# Check MariaDB is running
sudo service mysql status  # Linux
brew services list | grep mariadb  # macOS

# Reset database password in site_config.json
bench --site lms.test set-db-password new_password
```

#### Python Virtual Environment Issues

```bash
# Recreate the environment
cd frappe-bench
rm -rf env
bench setup env
```

#### Node Modules Issues

```bash
# Clear and reinstall
cd apps/lms
rm -rf node_modules yarn.lock
yarn install
```

#### Permission Errors

```bash
# Fix file permissions (Linux/macOS)
cd frappe-bench
chmod -R 755 .
```

#### Build Failures

```bash
# Clear cache and rebuild
bench clear-cache
bench clear-website-cache
bench build
```

### View Logs

```bash
# View all logs
bench --site lms.test console

# View error logs
tail -f logs/error.log

# View web request logs
tail -f logs/web.log

# View background job logs
tail -f logs/worker.log
```

### Reset Everything

If you need to start fresh:

```bash
# Drop the site (WARNING: Deletes all data!)
bench drop-site lms.test

# Remove the bench entirely
cd ..
rm -rf frappe-bench

# Start over from "Frappe Bench Setup"
```

## Next Steps

1. **Create Course Content**: Log into the Frappe Desk and start creating courses
2. **Configure Settings**: Visit LMS Settings in the Desk
3. **Customize Theme**: Modify frontend assets in `apps/lms/frontend/`
4. **Set Up Testing**: Install test dependencies with `bench get-app https://github.com/frappe/erpnext.git` if needed
5. **Deploy to Production**: Follow [Frappe Cloud](https://frappecloud.com) or set up your own server

## Additional Resources

- [Frappe Framework Documentation](https://frappeframework.com/docs)
- [Frappe LMS Repository](https://github.com/frappe/lms)
- [Frappe Forum](https://discuss.frappe.io)
- [Frappe School](https://frappe.school) - Free courses on Frappe development

## Contributing

When contributing to the LMS:

1. Create a new branch: `git checkout -b feature/your-feature`
2. Make your changes
3. Run tests: `bench --site lms.test run-tests --app lms`
4. Commit with semantic commit messages: `git commit -m "feat: add new feature"`
5. Push and create a pull request to the `develop` branch

See [CLAUDE.md](./CLAUDE.md) for detailed development guidelines.
