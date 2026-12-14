<?php
declare(strict_types=1);
if (PHP_SAPI !== 'cli' && !defined('M54_LAB')) exit(1);
$port = (int)getenv('M53_PORT');
if (!$port || !getenv('M53_MARK') || !getenv('M53_PASS')) throw new RuntimeException('fixture required');
$db = new PDO("mysql:host=127.0.0.1;port=$port;dbname=access;charset=utf8mb4", 'm53',
    getenv('M53_PASS'), [PDO::ATTR_EMULATE_PREPARES=>false, PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
if (!hash_equals(getenv('M53_MARK'), $db->query("SELECT nonce FROM lab_marker")->fetchColumn())) throw new RuntimeException('fixture mismatch');
$db->exec("SET time_zone='+00:00', sql_mode='STRICT_ALL_TABLES'");
