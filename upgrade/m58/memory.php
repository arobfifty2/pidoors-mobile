<?php
// Memory-only service regression. SQL dialect adjustments are test-only.
declare(strict_types=1);
use PiDoors\Mobile\Lifecycle;
use PiDoors\Mobile\Refusal;
require ($argv[2] ?? (__DIR__.'/../../pidoorserv/includes/mobile')).'/Lifecycle.php';
function check(bool $ok): void { if (!$ok) throw new Exception('Regression'); }
function denied(callable $fn): void {
    try { $fn(); } catch (Refusal $e) { return; }
    throw new Exception('Unexpected acceptance');
}
final class Memory extends PDO {
    public function exec(string $sql): int|false {
        if (str_starts_with($sql,'SET time_zone=')) return 0;
        return parent::exec($sql);
    }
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
