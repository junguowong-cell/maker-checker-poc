-- Run as a MySQL administrator on a local MySQL 8+ instance.
CREATE DATABASE IF NOT EXISTS maker_checker
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE maker_checker;

CREATE TABLE IF NOT EXISTS applications (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    application_number VARCHAR(36) NOT NULL,
    application_name VARCHAR(150) NOT NULL DEFAULT '',
    applicant_name VARCHAR(150) NOT NULL DEFAULT '',
    description TEXT NOT NULL,
    status ENUM('DRAFT', 'PENDING_CHECKER', 'CLOSED') NOT NULL DEFAULT 'DRAFT',
    created_by VARCHAR(30) NOT NULL,
    created_date DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    updated_by VARCHAR(30) NOT NULL,
    updated_date DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    submitted_date DATETIME(6) NULL,
    approved_by VARCHAR(30) NULL,
    approved_date DATETIME(6) NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uq_application_number (application_number)
) ENGINE=InnoDB;
