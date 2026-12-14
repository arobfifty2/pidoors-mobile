<?php
declare(strict_types=1);
if (PHP_SAPI !== 'cli') exit(1);
$port = (int)getenv('M53_PORT');
if (!$port || !getenv('M53_MARK') || !getenv('M53_PASS')) exit(2);
$db = new PDO("mysql:host=127.0.0.1;port=$port;dbname=access;charset=utf8mb4", 'm53',
    getenv('M53_PASS'), [PDO::ATTR_EMULATE_PREPARES=>false, PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
if (!hash_equals(getenv('M53_MARK'), $db->query("SELECT nonce FROM lab_marker")->fetchColumn())) exit(3);
$db->exec("SET time_zone='+00:00', sql_mode='STRICT_ALL_TABLES'");
// Exercise the existing route bodies without loading API bootstrap or contacting anything else.
function require_admin_auth() {}
function require_csrf() {}
function log_security_event(...$args) {}
function queue_controller_sync() {}
function json_success(...$args) { throw new Done; }
function json_error(...$args) { throw new Exception('unexpected route error'); }
class Done extends Exception {}
$root = dirname(__DIR__,2).'/pidoorserv/';
$api = file_get_contents($root.'api.php');
foreach (['card_where'=>$api,'sanitize_string'=>file_get_contents($root.'includes/security.php')] as $name=>$src) {
    if (!preg_match('/^function '.$name.'\(.*?^\}/ms',$src,$m)) throw new Exception($name);
    eval($m[0]);
}
$block = explode("if (\$resource === 'cards')", $api, 2)[1];
$block = explode('// LOGS', $block, 2)[0];
$run = function ($method, $id, $input) use ($block,$db) {
    $pdo_access = $db;
    $pdo = null;
    $_SESSION = ['user_id'=>1];
    try { eval($block); } catch (Done $ok) { return; }
    throw new Exception('missing result');
};
$ddl = $db->query('SHOW CREATE TABLE cards')->fetchColumn(1);
$db->exec(preg_replace('/^CREATE TABLE /','CREATE TEMPORARY TABLE ',$ddl));
$db->exec('CREATE TEMPORARY TABLE master_cards(card_id VARCHAR(32))');
$input = ['user_id'=>'88001','facility'=>'12','firstname'=>'Fictional'];
try {
    $run('POST',null,$input);
    echo "Base permits unscanned insert\n";
} catch (PDOException $error) {
    if ($error->errorInfo[1] !== 1048) throw $error;
    echo "BASE LIMIT: unscanned insert rejected (1048) on NOT NULL schema\n";
}
$db->exec('ALTER TABLE cards MODIFY card_id VARCHAR(32) NULL');
foreach (['unscanned'=>null, 'scanned'=>'FAKE-TEST'] as $variant=>$value) {
    $input['user_id']++;
    $run('POST',null,$input+['card_id'=>$value]);
    $id = $value ?? ('id:'.$db->lastInsertId());
    $run('PUT',$id,['firstname'=>'Revised']);
    if ($db->query("SELECT COUNT(*) FROM cards WHERE firstname='Revised'")->fetchColumn()!=1) throw new Exception('update');
    $run('DELETE',$id,[]);
    if ($db->query("SELECT COUNT(*) FROM cards WHERE firstname='Revised'")->fetchColumn()!=0) throw new Exception('delete');
    echo "PASS $variant PHP create/update/delete in temporary tables\n";
}
