<?php
// CLI unit seam. Extract four functions only. Never include the API bootstrap.
if (PHP_SAPI !== 'cli') exit(1);
$source = file_get_contents(dirname(__DIR__, 2) . '/pidoorserv/api.php');
foreach (['require_auth','require_admin_auth','require_csrf','card_where'] as $name) {
    if (!preg_match('/^function '. $name .'\(.*?^\}/ms', $source, $match)) {
        throw new Exception("Missing helper $name");
    }
    eval($match[0]);
}
function is_logged_in() { return isset($_SESSION['user_id']); }
function json_error($message, $status) { throw new RuntimeException($message, $status); }
function verify_csrf_token($token) { return $token === 'fixture'; }
$pdo = new class {
    public $row;
    function prepare($query) {
        if ($query !== 'SELECT admin, active FROM users WHERE id = ?') throw new Exception('review query');
        return $this;
    }
    function execute($args) {
        if ($args !== [7]) throw new Exception('session mismatch');
    }
    function fetch() { return $this->row; }
};
function expectStatus($expected) {
    $status = 200;
    try {
        require_admin_auth();
        require_csrf();
    } catch (RuntimeException $e) {
        $status = $e->getCode();
    }
    if ($expected !== $status) throw new Exception("Expected $expected, got $status");
}
$_SESSION = [];
expectStatus(401);
$_SESSION = ['user_id'=>7,'isadmin'=>true];
foreach ([false, ['admin'=>0,'active'=>1], ['admin'=>1,'active'=>0]] as $row) {
    $pdo->row = $row;
    expectStatus(403);
}
$pdo->row = ['admin'=>1,'active'=>1];
expectStatus(403);
$_SERVER['HTTP_X_CSRF_TOKEN'] = 'fixture';
expectStatus(200);
if (card_where('id:701') !== ['id = ?',701] || card_where('FAKE-A') !== ['card_id = ?','FAKE-A']) {
    throw new Exception('legacy card addressing changed');
}
echo "PASS 6 panel/CSRF cases and 2 card address forms\n";
