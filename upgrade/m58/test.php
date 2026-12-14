<?php
// Memory-only service regression. SQL dialect adjustments are test-only.
declare(strict_types=1);
use PiDoors\Mobile\Lifecycle;
use PiDoors\Mobile\Refusal;
require __DIR__.'/../../pidoorserv/includes/mobile/Lifecycle.php';
function check(bool $ok): void { if (!$ok) throw new Exception('Regression'); }
function denied(callable $fn): void {
    try { $fn(); } catch (Refusal $e) { return; }
    throw new Exception('Unexpected acceptance');
}
final class Memory extends PDO {
    public function prepare(string $query, array $options=[]): PDOStatement|false {
        return parent::prepare(str_replace(' FOR UPDATE','',$query),$options);
    }
}
$db = new Memory('sqlite::memory:');
$db->exec("PRAGMA foreign_keys=ON; ATTACH DATABASE ':memory:' AS users;
 CREATE TABLE users.users(id INTEGER PRIMARY KEY,admin INT,active INT);
 INSERT INTO users.users VALUES(7,1,1),(8,0,1);
 CREATE TABLE cards(id INTEGER PRIMARY KEY);
 CREATE TABLE access_groups(id INTEGER PRIMARY KEY);
 CREATE TABLE access_schedules(id INTEGER PRIMARY KEY)");
$sql = file_get_contents(__DIR__.'/0058.1.sql');
$sql = preg_replace('/ENUM\\([^)]+\\)/','TEXT',$sql);
$sql = preg_replace('/CHARACTER SET ascii COLLATE ascii_bin/','',$sql);
$sql = preg_replace('/(?:BIGINT|INT)(?: UNSIGNED)? AUTO_INCREMENT PRIMARY KEY/','INTEGER PRIMARY KEY',$sql);
$db->exec(str_replace([' ENGINE=InnoDB','IF(',' UNSIGNED'],['','IIF(',''],$sql));
$svc = new Lifecycle($db,gmdate('Y-m-d H:i:s'));
$admin = ['panel',7];
$create = ['owner'=>0,'op'=>'create','reason'=>'onboarding','label'=>'Fictional Indigo'];
denied(fn()=>$svc->apply(['panel',8],'a',$create));
$id=$svc->apply($admin,'a',$create)['id'];
$base=['owner'=>$id,'rev'=>1,'reason'=>'onboarding'];
$invite=['op'=>'invite','verified'=>true]+$base;
$i=$svc->apply($admin,'b',$invite);
$code=$i['invitationCode'];
check(strlen($code)===48 && !isset($svc->apply($admin,'b',$invite)['invitationCode']));
denied(fn()=>$svc->apply($admin,'duplicate',$invite));
$accept=['op'=>'accept','owner'=>$id,'rev'=>1,'identity'=>true,'binding'=>true,'id'=>$i['id'],'proof'=>$code];
$emp=['employee',$id];
denied(fn()=>$svc->apply($emp,'c',['proof'=>'bad']+$accept));
denied(fn()=>$svc->apply(['employee',99],'c',$accept));
$d=$svc->apply($emp,'c',$accept);
$session=$d['sessionProfile'];
check(strlen($session)===48 && $session!==$code);
denied(fn()=>$svc->apply($emp,'c',$accept));
check($db->query('SELECT digest FROM m58_profiles')->fetchColumn()===hash('sha256',$session,true));
$issue=['op'=>'issue','device'=>$d['device'],'until'=>gmdate('Y-m-d H:i:s',time()+3600)]+$base;
$card=$svc->apply($admin,'d',$issue)['id'];
denied(fn()=>$svc->apply($emp,'d',$issue));
$rev=1;
foreach (['suspend'=>'review','reinstate'=>'reviewed','revoke'=>'retired'] as $op=>$reason) {
    $req=['op'=>$op,'reason'=>$reason,'id'=>$card,'rev'=>$rev]+$base;
    $out=$svc->apply($admin,$op,$req);
    check($out['rev']===++$rev && $svc->apply($admin,$op,$req)===$out);
}
$replace=['op'=>'reissue','reason'=>'replacement','id'=>$card,'rev'=>$rev,'deviceRev'=>1]+$issue;
denied(fn()=>$svc->apply($admin,'bad',['deviceRev'=>2]+$replace));
$new=$svc->apply($admin,'replacement',$replace);
check($new['id']!==$card && $new['replaces']===$card);
$db->exec("CREATE TRIGGER reject_audit BEFORE INSERT ON m52_events BEGIN SELECT RAISE(ABORT,'test'); END");
$off=['op'=>'deactivate','reason'=>'offboarding']+$base;
try { $svc->apply($admin,'off',$off); throw new Exception('Missing audit failure'); }
catch(PDOException $e) { check(str_contains($e->getMessage(),'test')); }
check($db->query("SELECT COUNT(*) FROM m58_profiles WHERE revoked_at IS NULL")->fetchColumn()===1);
$db->exec('DROP TRIGGER reject_audit');
$svc->apply($admin,'off',$off);
check($db->query('SELECT COUNT(*) FROM m58_profiles WHERE revoked_at IS NULL')->fetchColumn()===0);
check($db->query("SELECT COUNT(*) FROM m52_credentials WHERE state='revoked'")->fetchColumn()===2);
check($db->query('SELECT COUNT(*) FROM cards')->fetchColumn()===0);
foreach ($db->query('SELECT response_json FROM m52_operations') as $row) {
    check(!str_contains($row[0],$code) && !str_contains($row[0],$session));
}
echo "PASS lifecycle, authority, handoff, replay, revisions, audit rollback, physical isolation\n";
