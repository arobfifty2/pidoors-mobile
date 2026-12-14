<?php
// Exercise the installed route implementation from CLI only, without an HTTP listener.
if (PHP_SAPI !== 'cli') exit(1);
require __DIR__.'/memory.php';
use PiDoors\Mobile\Lifecycle;
function secure_session_start($config) { $_SESSION['user_id']=7; }
function require_admin_auth() { if (in_array($GLOBALS['scenario'],['role','nonadmin'],true)) \PiDoors\Mobile\refuse(403,'admin'); }
function require_csrf() { \PiDoors\Mobile\refuse(403,'csrf'); }
$config=[];
$pdo_access=$db;
$db->sqliteCreateFunction('UTC_TIMESTAMP',fn()=>gmdate('Y-m-d H:i:s'));
$svc=new Lifecycle($db,gmdate('Y-m-d H:i:s'));
$admin=['panel',7];
$id=$svc->apply($admin,'a',['op'=>'create','label'=>'Fictional Indigo','reason'=>'onboarding','owner'=>0])['id'];
$i=$svc->apply($admin,'b',['op'=>'invite','owner'=>$id,'rev'=>1,'verified'=>true,'reason'=>'onboarding']);
$scenario=$argv[1];
$_SERVER=['REQUEST_URI'=>'/api/v1/me/state','HTTPS'=>'on','REQUEST_METHOD'=>'GET',
    'HTTP_HOST'=>'192.168.0.195','HTTP_AUTHORIZATION'=>'Bearer '.$i['invitationCode']];
switch ($scenario) {
    case 'history': case 'nonadmin': case 'bearer': case 'overflow': case 'missing':
        $_SERVER['REQUEST_URI']='/api/v1/admin/employees/'.($scenario==='missing'?987:$id).'/events';
        if ($scenario==='overflow') $_SERVER['REQUEST_URI'].='/before/18446744073709551616';
        if ($scenario!=='bearer') unset($_SERVER['HTTP_AUTHORIZATION']);
        break;
    case 'plain': unset($_SERVER['HTTPS']); break;
    case 'no-profile': unset($_SERVER['HTTP_AUTHORIZATION']); break;
    case 'expired': $db->exec("UPDATE m52_enrollments SET expires_at='2000-01-01'"); break;
    case 'role': case 'csrf': case 'capabilities': case 'mixed':
        $_SERVER['REQUEST_URI']='/api/v1/admin/capabilities';
        if ($scenario!=='mixed') unset($_SERVER['HTTP_AUTHORIZATION']);
        if ($scenario==='csrf') {
            $_SERVER['HTTP_ORIGIN']='https://192.168.0.195';
            $_SERVER['REQUEST_METHOD']='POST';
        }
        break;
    case 'accept':
        $_SERVER['REQUEST_METHOD']='POST';
        $_SERVER['REQUEST_URI']='/api/v1/me/enrollments/'.$i['id'].'/accept';
        break;
    case 'state': break;
    default: exit(1);
}
define('PIDOORS_MOBILE_ROUTE',true);
ob_start();
register_shutdown_function(function() use ($scenario,$i){
    $data=json_decode(ob_get_clean(),true,flags:JSON_THROW_ON_ERROR);
    $expected=['nonadmin'=>403,'bearer'=>403,'overflow'=>400,'missing'=>404,'no-profile'=>401,'expired'=>401,'role'=>403,'csrf'=>403,'plain'=>403,'mixed'=>403][$scenario]??200;
    check(http_response_code()===$expected);
    check(!str_contains(json_encode($data),$i['invitationCode']));
    if ($scenario==='history') {
        check(count($data['events'])===2 && $data['before']===null);
        check($data['events'][0]['actor_kind']==='panel' && $data['events'][0]['actor_id']===7);
        check(!isset($data['events'][0]['response_json']));
    }
    if ($scenario==='state') check($data['invitation']==='pending' && !$data['enforcement']);
    if ($scenario==='accept') check($data['invitation']==='accepted' && strlen($data['sessionProfile'])===48);
    if ($scenario==='capabilities') check($data['enabled']===true);
    echo "PASS $scenario\n";
});
require $argv[2].'/routes.php';
