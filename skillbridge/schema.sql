CREATE DATABASE IF NOT EXISTS skillbridge
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'skillbridge_user'@'localhost'
  IDENTIFIED BY 'change_this_password';
GRANT ALL PRIVILEGES ON skillbridge.* TO 'skillbridge_user'@'localhost';
FLUSH PRIVILEGES;

USE skillbridge;

-- Flask-SQLAlchemy creates/updates application tables from the models
-- when you run: flask --app app init-db
