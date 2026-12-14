-- 0058.1 additive only, selected database access
CREATE TABLE m52_employees (
  id INT AUTO_INCREMENT PRIMARY KEY, revision INT UNSIGNED NOT NULL DEFAULT 1, label VARCHAR(120) NOT NULL,
  enabled BOOLEAN NOT NULL DEFAULT TRUE CHECK (enabled IN (0,1))
) ENGINE=InnoDB;
CREATE TABLE m52_directory_links (
  tenant_id BINARY(16), object_id BINARY(16), employee_id INT NOT NULL,
  PRIMARY KEY(tenant_id, object_id), UNIQUE(tenant_id, employee_id),
  FOREIGN KEY(employee_id) REFERENCES m52_employees(id)
) ENGINE=InnoDB;
CREATE TABLE m52_card_links (
  card_pk INT PRIMARY KEY, employee_id INT NOT NULL,
  FOREIGN KEY(card_pk) REFERENCES cards(id) ON DELETE CASCADE,
  FOREIGN KEY(employee_id) REFERENCES m52_employees(id)
) ENGINE=InnoDB;
CREATE TABLE m52_enrollments (
  id INT AUTO_INCREMENT PRIMARY KEY, employee_id INT NOT NULL,
  verifier_digest BINARY(32) NOT NULL UNIQUE, expires_at DATETIME NOT NULL,
  state ENUM('pending','accepted','expired','canceled') NOT NULL,
  revision INT UNSIGNED NOT NULL DEFAULT 1,
  pending_owner INT GENERATED ALWAYS AS (IF(state='pending',employee_id,NULL)) STORED UNIQUE,
  UNIQUE(id,employee_id),
  FOREIGN KEY(employee_id) REFERENCES m52_employees(id)
) ENGINE=InnoDB;
CREATE TABLE m52_devices (
  id INT AUTO_INCREMENT PRIMARY KEY, employee_id INT NOT NULL, enrollment_id INT NOT NULL UNIQUE,
  state ENUM('bound','revoked') NOT NULL, revision INT UNSIGNED NOT NULL DEFAULT 1,
  UNIQUE(id,employee_id),
  FOREIGN KEY(enrollment_id,employee_id) REFERENCES m52_enrollments(id,employee_id)
) ENGINE=InnoDB;
CREATE TABLE m52_credentials (
  id INT PRIMARY KEY, employee_id INT NOT NULL, device_id INT NOT NULL,
  state ENUM('active','suspended','expired','revoked') NOT NULL,
  expires_at DATETIME NOT NULL, revision INT UNSIGNED NOT NULL DEFAULT 1,
  replaces_id INT UNIQUE,
  live_device INT GENERATED ALWAYS AS (IF(state IN ('active','suspended'),device_id,NULL)) STORED UNIQUE,
  UNIQUE(id,employee_id),
  FOREIGN KEY(device_id,employee_id) REFERENCES m52_devices(id,employee_id),
  FOREIGN KEY(replaces_id,employee_id) REFERENCES m52_credentials(id,employee_id),
  CHECK (replaces_id IS NULL OR replaces_id <> id)
) ENGINE=InnoDB;
-- At most one explicit policy per mobile credential. No copied physical rights.
CREATE TABLE m52_policy (
  credential_id INT PRIMARY KEY, group_id INT NULL, schedule_id INT NULL,
  FOREIGN KEY(credential_id) REFERENCES m52_credentials(id),
  FOREIGN KEY(group_id) REFERENCES access_groups(id) ON DELETE SET NULL,
  FOREIGN KEY(schedule_id) REFERENCES access_schedules(id) ON DELETE SET NULL
) ENGINE=InnoDB;
CREATE TABLE m52_operations (
  correlation_id CHAR(32) CHARACTER SET ascii COLLATE ascii_bin PRIMARY KEY,
  actor_kind ENUM('panel','employee','system') NOT NULL, actor_id INT NOT NULL,
  request_id VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  request_digest BINARY(32) NOT NULL, response_json JSON NOT NULL,
  occurred_at DATETIME(6) NOT NULL,
  UNIQUE(actor_kind,actor_id,request_id)
) ENGINE=InnoDB;
CREATE TABLE m52_events (
  event_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  correlation_id CHAR(32) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  subject_kind ENUM('employee','card_link','enrollment','device','credential','policy') NOT NULL,
  subject_id INT NOT NULL, revision INT UNSIGNED NOT NULL,
  action_name VARCHAR(32) NOT NULL, before_state VARCHAR(24), after_state VARCHAR(24),
  occurred_at DATETIME(6) NOT NULL, reason_code VARCHAR(40) NOT NULL,
  UNIQUE(subject_kind,subject_id,revision),
  FOREIGN KEY(correlation_id) REFERENCES m52_operations(correlation_id)
) ENGINE=InnoDB;
CREATE TABLE m58_profiles (
  device_id INT PRIMARY KEY,
  digest BINARY(32) NOT NULL UNIQUE,
  expires_at DATETIME NOT NULL,
  revoked_at DATETIME NULL,
  FOREIGN KEY(device_id) REFERENCES m52_devices(id)
) ENGINE=InnoDB;
