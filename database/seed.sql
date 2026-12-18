USE maker_checker;
SET time_zone = '+00:00';

-- Re-running seeds does not overwrite edited records.
INSERT INTO applications
(application_number, application_name, applicant_name, description, status,
 created_by, updated_by, created_date, updated_date, submitted_date, approved_by, approved_date)
VALUES
('APP-DEMO-001', 'Supplier onboarding', 'Alex Tan', 'Draft application for a new supplier.',
 'DRAFT', 'MAKER', 'MAKER', UTC_TIMESTAMP(6), UTC_TIMESTAMP(6), NULL, NULL, NULL),
('APP-DEMO-002', 'Access request', 'Nur Aisyah', 'Request access to the finance reporting system.',
 'PENDING_CHECKER', 'MAKER', 'MAKER', UTC_TIMESTAMP(6), UTC_TIMESTAMP(6), UTC_TIMESTAMP(6), NULL, NULL),
('APP-DEMO-003', 'Account update', 'Daniel Lim', 'Update contact information.',
 'CLOSED', 'MAKER', 'CHECKER', UTC_TIMESTAMP(6), UTC_TIMESTAMP(6), UTC_TIMESTAMP(6), 'CHECKER', UTC_TIMESTAMP(6))
ON DUPLICATE KEY UPDATE application_number = applications.application_number;
