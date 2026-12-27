-- Run as MySQL root AFTER 'python manage.py migrate'. Change the passwords.
CREATE USER 'sfbs_app'@'localhost' IDENTIFIED BY 'CHANGE_ME_app';
GRANT SELECT, INSERT, UPDATE, DELETE ON sports_facility_booking.Roles TO 'sfbs_app'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sports_facility_booking.Users TO 'sfbs_app'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sports_facility_booking.Users_groups TO 'sfbs_app'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sports_facility_booking.Users_user_permissions TO 'sfbs_app'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sports_facility_booking.Sports TO 'sfbs_app'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sports_facility_booking.Facilities TO 'sfbs_app'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sports_facility_booking.Booking_Slots TO 'sfbs_app'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sports_facility_booking.Bookings TO 'sfbs_app'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sports_facility_booking.django_session TO 'sfbs_app'@'localhost';
-- Audit log is append-only for the web application
GRANT SELECT, INSERT ON sports_facility_booking.Audit_Logs TO 'sfbs_app'@'localhost';
GRANT SELECT ON sports_facility_booking.django_content_type TO 'sfbs_app'@'localhost';
GRANT SELECT ON sports_facility_booking.django_migrations TO 'sfbs_app'@'localhost';
GRANT SELECT ON sports_facility_booking.auth_permission TO 'sfbs_app'@'localhost';
GRANT SELECT ON sports_facility_booking.auth_group TO 'sfbs_app'@'localhost';
GRANT SELECT ON sports_facility_booking.auth_group_permissions TO 'sfbs_app'@'localhost';
CREATE USER 'sfbs_backup'@'localhost' IDENTIFIED BY 'CHANGE_ME_backup';
GRANT SELECT, SHOW VIEW, TRIGGER, LOCK TABLES ON sports_facility_booking.* TO 'sfbs_backup'@'localhost';
GRANT PROCESS ON *.* TO 'sfbs_backup'@'localhost';
-- Encryption at rest (needs a MySQL keyring component enabled first)
ALTER TABLE sports_facility_booking.Users ENCRYPTION='Y';
ALTER TABLE sports_facility_booking.Bookings ENCRYPTION='Y';
ALTER TABLE sports_facility_booking.Audit_Logs ENCRYPTION='Y';
-- After TLS is set up:  ALTER USER 'sfbs_app'@'localhost' REQUIRE SSL;
