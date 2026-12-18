-- For a backed-up V6.4 schema only. Check index names first. Do not run after schema.sql.
ALTER TABLE `crm_lead` ADD INDEX ix_page (owner,created,rid), ADD INDEX ix_recent (created,rid);
ALTER TABLE `crm_follow_up` ADD INDEX ix_page (owner,created,rid), ADD INDEX ix_recent (created,rid);
ALTER TABLE `prospect_profile` ADD INDEX ix_page (owner,created,rid), ADD INDEX ix_recent (created,rid);
ALTER TABLE `formal_customer_profile` ADD INDEX ix_page (owner,created,rid), ADD INDEX ix_recent (created,rid);
