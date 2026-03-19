#!/usr/bin/env python3
"""
How to Use:

Copy to your Linux machine
Make executable: chmod +x postgresql_setup.py
Run: sudo python3 postgresql_setup.py
Script Flow:

Checks PostgreSQL installation
If not installed, offers installation
Prompts for username, password, database name
Creates user/database or updates if exists
Tests the connection
Displays connection details

PostgreSQL Installation and Configuration Script
Designed for Linux systems
Handles: Installation, User Creation, Database Setup
"""

import subprocess
import sys
import os
import re
from getpass import getpass
from pathlib import Path


class PostgreSQLSetup:
    def __init__(self):
        self.username = None
        self.password = None
        self.dbname = None
        self.pg_installed = False
        
    def check_postgresql_installed(self):
        """Check if PostgreSQL is already installed"""
        try:
            result = subprocess.run(
                ['psql', '--version'],
                capture_output=True,
                text=True,
                timeout=5
            )
            self.pg_installed = result.returncode == 0
            if self.pg_installed:
                print(f"✓ PostgreSQL is already installed: {result.stdout.strip()}")
            return self.pg_installed
        except FileNotFoundError:
            print("✗ PostgreSQL is not installed")
            return False
        except Exception as e:
            print(f"✗ Error checking PostgreSQL: {e}")
            return False

    def install_postgresql(self):
        """Download and install PostgreSQL"""
        print("\n📦 Installing PostgreSQL...")
        try:
            # Update package manager
            print("Updating package manager...")
            subprocess.run(
                ['sudo', 'apt-get', 'update'],
                check=True,
                timeout=300
            )
            
            # Install PostgreSQL
            print("Installing PostgreSQL server and client...")
            subprocess.run(
                ['sudo', 'apt-get', 'install', '-y', 'postgresql', 'postgresql-contrib'],
                check=True,
                timeout=600
            )
            
            # Start PostgreSQL service
            print("Starting PostgreSQL service...")
            subprocess.run(
                ['sudo', 'systemctl', 'start', 'postgresql'],
                check=True,
                timeout=30
            )
            
            # Enable on boot
            subprocess.run(
                ['sudo', 'systemctl', 'enable', 'postgresql'],
                check=True,
                timeout=30
            )
            
            print("✓ PostgreSQL installed and started successfully!")
            self.pg_installed = True
            return True
            
        except subprocess.CalledProcessError as e:
            print(f"✗ Installation failed: {e}")
            return False
        except Exception as e:
            print(f"✗ Unexpected error during installation: {e}")
            return False

    def get_configuration(self, is_first_run=True):
        """Get configuration input from user"""
        print("\n⚙️  PostgreSQL Configuration")
        print("-" * 40)
        
        if is_first_run:
            message = "Enter new "
        else:
            message = "Update "
        
        # Get username
        while True:
            self.username = input(f"{message}PostgreSQL username (default: postgres): ").strip()
            if not self.username:
                self.username = "postgres"
            if re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', self.username):
                break
            print("✗ Invalid username. Use alphanumeric characters and underscore only.")
        
        # Get password
        while True:
            self.password = getpass(f"{message}PostgreSQL password: ")
            if not self.password:
                print("✗ Password cannot be empty.")
                continue
            
            confirm = getpass("Confirm password: ")
            if self.password == confirm:
                break
            print("✗ Passwords do not match. Try again.")
        
        # Get database name
        while True:
            self.dbname = input(f"{message}Database name (default: mydb): ").strip()
            if not self.dbname:
                self.dbname = "mydb"
            if re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', self.dbname):
                break
            print("✗ Invalid database name. Use alphanumeric characters and underscore only.")
        
        print(f"\n📝 Configuration Summary:")
        print(f"   Username: {self.username}")
        print(f"   Database: {self.dbname}")
        print(f"   Password: {'*' * len(self.password)}")

    def user_exists(self, username):
        """Check if PostgreSQL user exists"""
        try:
            result = subprocess.run(
                ['sudo', '-u', 'postgres', 'psql', '-t', '-c',
                 f"SELECT 1 FROM pg_user WHERE usename = '{username}';"],
                capture_output=True,
                text=True,
                timeout=10
            )
            return result.returncode == 0 and result.stdout.strip() == '1'
        except Exception as e:
            print(f"✗ Error checking user existence: {e}")
            return False

    def database_exists(self, dbname):
        """Check if database exists"""
        try:
            result = subprocess.run(
                ['sudo', '-u', 'postgres', 'psql', '-t', '-c',
                 f"SELECT 1 FROM pg_database WHERE datname = '{dbname}';"],
                capture_output=True,
                text=True,
                timeout=10
            )
            return result.returncode == 0 and result.stdout.strip() == '1'
        except Exception as e:
            print(f"✗ Error checking database existence: {e}")
            return False

    def setup_user_and_database(self):
        """Create/update PostgreSQL user and database"""
        print("\n🔧 Setting up PostgreSQL User and Database...")
        
        try:
            # Check if user exists
            if self.user_exists(self.username):
                print(f"⚠️  User '{self.username}' already exists.")
                update = input("Do you want to update the password? (y/n): ").lower()
                if update == 'y':
                    self._update_user_password()
                else:
                    print("Skipping user password update.")
            else:
                # Create new user
                print(f"Creating user '{self.username}'...")
                subprocess.run(
                    ['sudo', '-u', 'postgres', 'psql', '-c',
                     f"CREATE USER {self.username} WITH PASSWORD '{self.password}';"],
                    check=True,
                    timeout=10
                )
                print(f"✓ User '{self.username}' created successfully!")
            
            # Check if database exists
            if self.database_exists(self.dbname):
                print(f"⚠️  Database '{self.dbname}' already exists.")
                update = input("Do you want to update the owner? (y/n): ").lower()
                if update == 'y':
                    self._update_database_owner()
                else:
                    print("Skipping database update.")
            else:
                # Create new database
                print(f"Creating database '{self.dbname}'...")
                subprocess.run(
                    ['sudo', '-u', 'postgres', 'psql', '-c',
                     f"CREATE DATABASE {self.dbname} OWNER {self.username};"],
                    check=True,
                    timeout=10
                )
                print(f"✓ Database '{self.dbname}' created successfully!")
            
            # Grant privileges
            print(f"Granting privileges to '{self.username}' on '{self.dbname}'...")
            subprocess.run(
                ['sudo', '-u', 'postgres', 'psql', '-c',
                 f"GRANT ALL PRIVILEGES ON DATABASE {self.dbname} TO {self.username};"],
                check=True,
                timeout=10
            )
            print(f"✓ Privileges granted successfully!")
            
            return True
            
        except subprocess.CalledProcessError as e:
            print(f"✗ Setup failed: {e}")
            return False
        except Exception as e:
            print(f"✗ Unexpected error during setup: {e}")
            return False

    def _update_user_password(self):
        """Update existing user password"""
        try:
            subprocess.run(
                ['sudo', '-u', 'postgres', 'psql', '-c',
                 f"ALTER USER {self.username} WITH PASSWORD '{self.password}';"],
                check=True,
                timeout=10
            )
            print(f"✓ Password for '{self.username}' updated successfully!")
            return True
        except subprocess.CalledProcessError as e:
            print(f"✗ Password update failed: {e}")
            return False

    def _update_database_owner(self):
        """Update database owner"""
        try:
            subprocess.run(
                ['sudo', '-u', 'postgres', 'psql', '-c',
                 f"ALTER DATABASE {self.dbname} OWNER TO {self.username};"],
                check=True,
                timeout=10
            )
            print(f"✓ Database '{self.dbname}' owner updated successfully!")
            return True
        except subprocess.CalledProcessError as e:
            print(f"✗ Database owner update failed: {e}")
            return False

    def test_connection(self):
        """Test PostgreSQL connection"""
        print("\n🧪 Testing PostgreSQL Connection...")
        try:
            # Note: This requires PGPASSWORD env variable or password prompt
            env = os.environ.copy()
            env['PGPASSWORD'] = self.password
            
            result = subprocess.run(
                ['psql', '-h', 'localhost', '-U', self.username, '-d', self.dbname, '-c', 'SELECT version();'],
                capture_output=True,
                text=True,
                timeout=10,
                env=env
            )
            
            if result.returncode == 0:
                print("✓ Connection successful!")
                print(f"   {result.stdout.split(chr(10))[0]}")
                return True
            else:
                print(f"✗ Connection failed: {result.stderr}")
                return False
                
        except Exception as e:
            print(f"✗ Error testing connection: {e}")
            return False

    def run(self):
        """Main execution flow"""
        print("=" * 50)
        print("PostgreSQL Installation and Setup Script")
        print("=" * 50)
        
        # Check if running with sudo privileges
        if os.geteuid() != 0 and not self._check_sudo_access():
            print("✗ This script requires sudo privileges.")
            sys.exit(1)
        
        # Check if PostgreSQL is installed
        if not self.check_postgresql_installed():
            # Install PostgreSQL
            install = input("\nDo you want to install PostgreSQL? (y/n): ").lower()
            if install == 'y':
                if not self.install_postgresql():
                    print("✗ Failed to install PostgreSQL. Exiting.")
                    sys.exit(1)
            else:
                print("Exiting without installation.")
                sys.exit(0)
        
        # Get configuration
        self.get_configuration(is_first_run=not self.pg_installed)
        
        # Setup user and database
        if not self.setup_user_and_database():
            print("✗ Failed to setup user and database.")
            sys.exit(1)
        
        # Test connection
        test = input("\nDo you want to test the connection? (y/n): ").lower()
        if test == 'y':
            self.test_connection()
        
        print("\n" + "=" * 50)
        print("✓ PostgreSQL setup completed successfully!")
        print("=" * 50)
        print("\nConnection Details:")
        print(f"  Host: localhost")
        print(f"  Port: 5432")
        print(f"  Username: {self.username}")
        print(f"  Database: {self.dbname}")
        print("\nTo connect to the database:")
        print(f"  psql -h localhost -U {self.username} -d {self.dbname}")

    def _check_sudo_access(self):
        """Check if user has sudo access without password"""
        try:
            subprocess.run(
                ['sudo', '-n', 'true'],
                capture_output=True,
                timeout=5
            )
            return True
        except:
            return False


if __name__ == "__main__":
    try:
        setup = PostgreSQLSetup()
        setup.run()
    except KeyboardInterrupt:
        print("\n\n✗ Script interrupted by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        sys.exit(1)
