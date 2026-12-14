<?php
declare(strict_types=1);
if (PHP_SAPI !== 'cli') exit(1);
$port = (int)getenv('M53_PORT');
if (!$port || !getenv('M53_MARK') || !getenv('M53_PASS')) exit(2);
$db = new PDO("mysql:host=127.0.0.1;port=$port;dbname=access;charset=utf8mb4", 'm53',
    getenv('M53_PASS'), [PDO::ATTR_EMULATE_PREPARES=>false, PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
if (!hash_equals(getenv('M53_MARK'), $db->query("SELECT nonce FROM lab_marker")->fetchColumn())) exit(3);
$db->exec("SET time_zone='+00:00', sql_mode='STRICT_ALL_TABLES'");
echo "ready\n";
require __DIR__.'/Simulation.php';
$job = json_decode(fgets(STDIN),true,flags:JSON_THROW_ON_ERROR);
try {
    if (isset($job['snapshot'])) {
        $result = [];
        foreach (['employees','enrollments','devices','credentials','events','operations','cards'] as $table) {
            $name = $table === 'cards' ? 'cards' : "m52_$table";
            $fields = match ($table) {
                'operations'=>'correlation_id,actor_kind,actor_id,request_id',
                'enrollments'=>'id,employee_id,state,revision',
                default=>'*'
            };
            $result[$table] = $db->query("SELECT $fields FROM $name ORDER BY 1")->fetchAll(PDO::FETCH_ASSOC);
        }
    } elseif (isset($job['grants'])) {
        $result = [];
        foreach (['m52_events','m52_operations','cards'] as $table) {
            foreach (["UPDATE $table SET ".($table==='cards'?'id=id':'correlation_id=correlation_id'),
                      "DELETE FROM $table"] as $sql) {
                try {
                    $db->exec("$sql WHERE 1=0");
                    throw new LogicException("Excess privileges");
                } catch (PDOException $e) {
                    $result[] = $e->errorInfo[1];
                }
            }
        }
    } else {
        $result = (new Simulation($db,$job['now']))->apply(
            $job['actor'],$job['key'],$job['request'],$job['fault'] ?? false);
    }
} catch (Refusal $e) {
    $result = ['error'=>$e->getMessage()];
} catch (PDOException $e) {
    $result = ['sql'=>$e->errorInfo[1]];
}
echo json_encode($result, JSON_THROW_ON_ERROR)."\n";
