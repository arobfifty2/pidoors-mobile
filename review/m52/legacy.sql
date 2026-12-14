INSERT INTO users.users(id,user_name,user_email,user_pass,admin,active) VALUES
 (1,'panel-a','operator@example.invalid','disabled',1,1),
 (2,'panel-b','viewer@example.invalid','disabled',0,1),
 (3,'panel-c','former@example.invalid','disabled',1,0);
INSERT INTO doors(name,location) VALUES ('Sim-A','Fixture'),('Sim-B','Fixture');
INSERT INTO access_groups(id,name,doors) VALUES (901,'Fixture Team','["Sim-B"]');
INSERT INTO access_schedules(id,name,is_24_7,monday_start,monday_end)
 VALUES (902,'Fixture Shift',0,'09:00','17:00');
INSERT INTO schedule_windows(schedule_id,day_of_week,start_time,end_time)
 VALUES (902,0,'09:00','12:00'),(902,0,'13:00','17:00');
INSERT INTO holidays(name,date,recurring,access_denied) VALUES ('Fixture Day','2030-01-01',1,1);
INSERT INTO cards(id,card_id,user_id,facility,card_type,doors,active,group_id,schedule_id) VALUES
 (701,'FAKE-A','F1','SIM','wiegand','Sim-A',1,901,902),
 (702,'FAKE-B','F2','SIM','nfc','Sim-B',0,NULL,NULL);
