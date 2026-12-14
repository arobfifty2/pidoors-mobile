<?php
declare(strict_types=1);
use PiDoors\Mobile\Lifecycle;
use PiDoors\Mobile\Refusal;
if (PHP_SAPI!=='cli' || !getenv('M53_MARK')) exit(1);
$web=__DIR__.'/../../pidoorserv';
require $web.'/includes/mobile/Lifecycle.php';
require $web.'/includes/security.php';
require getcwd().'/auth.php';
function check(bool $ok): void { if (!$ok) throw new Exception('Failed check at '.debug_backtrace()[0]['line']); }
function rejected(callable $fn): void {
    try { $fn(); } catch(Refusal $e) { return; }
    throw new Exception('Expected rejection');
}
function connection(string $schema): PDO {
    $port=(int)getenv('M53_PORT');
    return new PDO("mysql:host=127.0.0.1;port=$port;dbname=$schema;charset=utf8mb4",
        'm53',getenv('M53_PASS'),[PDO::ATTR_EMULATE_PREPARES=>false,PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
}
$pdo=connection('users');
$db=$pdo_access=connection('access');
check(hash_equals(getenv('M53_MARK'),$db->query('SELECT nonce FROM lab_marker')->fetchColumn()));
$db->exec("SET time_zone='+00:00', sql_mode='STRICT_ALL_TABLES'");
require __DIR__.'/permissions.php';
check(compatible($pdo,$pdo_access));
session_save_path(getcwd());
secure_session_start(['session_name'=>'M58TEST','session_timeout'=>3600]);
$_SESSION['email']='operator@example.invalid';
$_SESSION['user_id']=['viewer'=>2,'disabled'=>3][$argv[1]]??1;
require_admin_auth();
$_SERVER['HTTP_X_CSRF_TOKEN']=$argv[1]==='csrf'?'invalid':generate_csrf_token();
require_csrf();
session_write_close();
if ($argv[1]!=='lifecycle') exit("PASS\n");
$cards=fn()=>$db->query('SELECT * FROM cards ORDER BY id')->fetchAll(PDO::FETCH_ASSOC);
$before=$cards();
$svc=new Lifecycle($db,gmdate('Y-m-d H:i:s'));
$panel=['panel',1];
foreach ([false,true] as $suspended) {
    $key=$suspended?'s':'a';
    $owner=$svc->apply($panel,$key,['op'=>'create','owner'=>0,'label'=>'Fictional Indigo','reason'=>'onboarding'])['id'];
    $base=['owner'=>$owner,'reason'=>'onboarding','rev'=>1];
    $inv=['op'=>'invite']+$base;
    $i=$svc->apply($panel,$key.'invite',$inv);
    check(!isset($svc->apply($panel,$key.'invite',$inv)['invitationCode']));
    $accept=['op'=>'accept','owner'=>$owner,'id'=>$i['id'],'rev'=>1,'proof'=>$i['invitationCode']];
    $d=$svc->apply(['employee',$owner],'accept',$accept);
    rejected(fn()=>$svc->apply(['employee',$owner],'accept',$accept));
    $issue=['op'=>'issue','device'=>$d['device'],'until'=>gmdate('Y-m-d H:i:s',time()+3600)]+$base;
    $old=$svc->apply($panel,$key.'issue',$issue)['id'];
    $rev=1;
    if ($suspended) {
        $op=['op'=>'suspend','reason'=>'review','id'=>$old]+$base;
        $rev=$svc->apply($panel,$key.'suspend',$op)['rev'];
        $rev=$svc->apply($panel,$key.'restore',['op'=>'reinstate','reason'=>'reviewed','rev'=>$rev]+$op)['rev'];
        $rev=$svc->apply($panel,$key.'again',['rev'=>$rev]+$op)['rev'];
    }
    $db->prepare("UPDATE m52_credentials SET expires_at=UTC_TIMESTAMP()-INTERVAL 1 MINUTE WHERE id=?")->execute([$old]);
    $replace=['op'=>'reissue','id'=>$old,'deviceRev'=>1,'reason'=>'replacement','rev'=>$rev]+$issue;
    foreach ([['rev'=>$rev+1],['deviceRev'=>2],['until'=>'2000-01-01 00:00:00']] as $bad)
        rejected(fn()=>$svc->apply($panel,$key.'bad',$bad+$replace));
    check($db->query("SELECT revision FROM m52_credentials WHERE id=$old")->fetchColumn()===$rev);
    $new=$svc->apply($panel,$key.'replace',$replace);
    check($svc->apply($panel,$key.'replace',$replace)===$new);
    check($new['id']!==$old && $new['replaces']===$old && $new['rev']===1);
    check($db->query("SELECT state,revision FROM m52_credentials WHERE id=$old")->fetch(PDO::FETCH_NUM)===['expired',$rev+1]);
    $events=$db->prepare('SELECT action_name FROM m52_events WHERE correlation_id=? ORDER BY event_id');
    $events->execute([$new['correlation']]);
    check($events->fetchAll(PDO::FETCH_COLUMN)===['expire','reissue']);
    $svc->apply($panel,$key.'off',['op'=>'deactivate','reason'=>'offboarding']+$base);
    check($db->query("SELECT COUNT(*) FROM m58_profiles WHERE revoked_at IS NULL")->fetchColumn()===0);
}
require $web.'/includes/mobile/history.php';
// Interleave two new owners with identical labels. Revisions overlap deliberately.
$owners=[];
foreach (['x','y'] as $prefix) {
    $owners[]=$svc->apply($panel,$prefix,['op'=>'create','owner'=>0,'label'=>'Fictional Indigo','reason'=>'onboarding'])['id'];
}
foreach (range(1,12) as $n) foreach ($owners as $owner) {
    $prefix="test-$owner-$n";
    $inv=$svc->apply($panel,$prefix,['op'=>'invite','owner'=>$owner,'rev'=>1,'reason'=>'onboarding']);
    $svc->apply($panel,$prefix.'cancel',['op'=>'cancel','owner'=>$owner,'id'=>$inv['id'],'rev'=>1,'reason'=>'withdrawn']);
}
foreach ($owners as $owner) {
    $expected=$db->query("SELECT event_id FROM m52_events WHERE
       (subject_kind='employee' AND subject_id=$owner) OR
       (subject_kind='enrollment' AND subject_id IN (SELECT id FROM m52_enrollments WHERE employee_id=$owner))
       ORDER BY event_id DESC")->fetchAll(PDO::FETCH_COLUMN);
    $ids=[]; $cursor=null;
    do {
        $page=\PiDoors\Mobile\employeeHistory($db,$owner,$cursor);
        check(count($page['events'])<=10 && $page['employeeId']===$owner);
        foreach ($page['events'] as $event) {
            check($event['actor_kind']==='panel' && $event['actor_id']===1);
            check(isset($event['occurred_at'],$event['revision'],$event['reason_code'],$event['correlation_id']));
            $ids[]=(int)$event['event_id'];
        }
        $cursor=$page['before'];
        check(count($ids)<=25);
    } while ($cursor!==null);
    check($ids===$expected && count($ids)===25);
}
check($cards()===$before && count($before)===2);
echo "PASS\n";
