CREATE TABLE IF NOT EXISTS measurements (
    id CHAR(36) PRIMARY KEY,
    turbine_id VARCHAR(255) NOT NULL,
    measured_at VARCHAR(40) NOT NULL,
    temperature_c DOUBLE PRECISION NOT NULL,
    alarm_required BOOLEAN NOT NULL,
    UNIQUE (turbine_id, measured_at)
);
CREATE TABLE IF NOT EXISTS domain_events (
    measurement_id CHAR(36) NOT NULL,
    event_type VARCHAR(64) NOT NULL,
    PRIMARY KEY (measurement_id, event_type),
    FOREIGN KEY (measurement_id) REFERENCES measurements(id)
);
CREATE TABLE IF NOT EXISTS alarms (
    measurement_id CHAR(36) PRIMARY KEY,
    status VARCHAR(32) NOT NULL,
    FOREIGN KEY (measurement_id) REFERENCES measurements(id)
);
