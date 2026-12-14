INSERT INTO m52_employees(id,label,enabled) VALUES (1,'Fictional Avery',1),(2,'Fictional Jules',1);
INSERT INTO m52_card_links VALUES (701,1),(702,1);
INSERT INTO m52_enrollments(id,employee_id,verifier_digest,expires_at,state) VALUES
 (41,1,UNHEX(SHA2('fixture-a',256)),'2031-01-01','accepted'),
 (42,1,UNHEX(SHA2('fixture-b',256)),'2031-01-01','accepted'),
 (43,1,UNHEX(SHA2('fixture-c',256)),'2031-01-01','pending');
INSERT INTO m52_devices(id,employee_id,enrollment_id,state) VALUES (51,1,41,'bound'),(52,1,42,'bound');
INSERT INTO m52_credentials(id,employee_id,device_id,state,expires_at) VALUES
 (61,1,51,'active','2032-01-01'),(62,1,52,'active','2032-01-01');
INSERT INTO m52_policy VALUES (61,901,902);
