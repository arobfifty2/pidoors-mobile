<?php
// Read-only. Use the application's own connections and effective user.
if (PHP_SAPI !== 'cli') exit(1);
function compatible(PDO $pdo, PDO $pdo_access): bool {
    if ($pdo->query('SELECT DATABASE()')->fetchColumn()!=='users' ||
        $pdo_access->query('SELECT DATABASE()')->fetchColumn()!=='access') return false;
    $pdo->query('SELECT id,admin,active FROM users LIMIT 0');
    $pdo_access->query('SELECT id,admin,active FROM users.users LIMIT 0');
    $pdo_access->query('SELECT id,active FROM cards LIMIT 0');
    $privileges = $pdo_access->query("SELECT PRIVILEGE_TYPE FROM information_schema.SCHEMA_PRIVILEGES
        WHERE TABLE_SCHEMA='access' AND GRANTEE=CONCAT(QUOTE(SUBSTRING_INDEX(CURRENT_USER(),'@',1)),
          '@',QUOTE(SUBSTRING_INDEX(CURRENT_USER(),'@',-1)))")->fetchAll(PDO::FETCH_COLUMN);
    return !array_diff(['SELECT','INSERT','UPDATE'],$privileges);
}
if (!isset($pdo_access)) {
    require '/var/www/pidoors/database/db_connection.php';
    if (!compatible($pdo,$pdo_access)) exit(1);
    echo "COMPATIBLE";
}
