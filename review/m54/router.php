<?php
declare(strict_types=1);
// The PHP development server uses an empty document root. Never fall through to files.
if (PHP_SAPI !== 'cli-server' || !getenv('M54_HOST') ||
    ($_SERVER['HTTP_HOST'] ?? '') !== getenv('M54_HOST') ||
    $_SERVER['REMOTE_ADDR'] !== '127.0.0.1') {
    http_response_code(403);
    exit;
}
define('M54_LAB', true);
require __DIR__.'/../m53/Simulation.php';
header('Cache-Control: no-store');
header('X-Content-Type-Options: nosniff');
header("Content-Security-Policy: default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'");
header('Referrer-Policy: same-origin');

function reply(array $data, int $status=200): never {
    http_response_code($status);
    header('Content-Type: application/json');
    echo json_encode($data, JSON_THROW_ON_ERROR);
    exit;
}
function refuse(int $status, string $code): never {
    reply(['error'=>$code], $status);
}
function rows(PDO $db, string $sql): array {
    return $db->query($sql)->fetchAll(PDO::FETCH_ASSOC);
}
function positive(mixed $id): int {
    if (!is_int($id) || $id < 1 || $id > 2147483647) refuse(422,'invalid-id');
    return $id;
}
function inputBody(): array {
    if (strtolower(trim(explode(';', $_SERVER['CONTENT_TYPE'] ?? '')[0])) !== 'application/json') {
        refuse(415,'json-required');
    }
    $raw = file_get_contents('php://input',false,null,0,4097);
    if (strlen($raw)>4096) refuse(413,'too-large');
    $body = json_decode($raw, false, 4, JSON_THROW_ON_ERROR);
    if (!is_object($body)) refuse(400,'object-required');
    return (array)$body;
}
function command(PDO $db, string $path, array $body): array {
    $fields = ['reasonCode'];
    $r = ['owner'=>0, 'reason'=>$body['reasonCode'] ?? null];
    if ($path === 'employees') {
        $fields[] = 'label';
        if (!is_string($body['label'] ?? null)) refuse(422,'label');
        $r += ['op'=>'create','label'=>$body['label']];
    } else {
        if (!preg_match('~^(employees|devices|credentials|enrollments)/([1-9][0-9]{0,9})/([a-z]+)$~D',$path,$m)) {
            refuse(404,'route');
        }
        $id = positive((int)$m[2]);
        $op = [
            'employees'=>['deactivate'=>'deactivate','reactivate'=>'reactivate','enrollments'=>'invite'],
            'devices'=>['revoke'=>'lose','credentials'=>'issue'],
            'credentials'=>['suspend'=>'suspend','reinstate'=>'reinstate','revoke'=>'revoke','reissue'=>'reissue'],
            'enrollments'=>['cancel'=>'cancel'],
        ][$m[1]][$m[3]] ?? null;
        if (!$op) refuse(404,'route');
        if (!preg_match('/^"([1-9][0-9]{0,9})"$/D', $_SERVER['HTTP_IF_MATCH'] ?? '', $version)) {
            refuse(428,'revision-required');
        }
        $r['rev'] = positive((int)$version[1]);
        $r['op'] = $op;
        if ($m[1] === 'employees') {
            $r['owner'] = $id;
        } else {
            // The resource family is fixed by the route allowlist. Service locks and rechecks ownership.
            $lookup = $db->prepare("SELECT employee_id FROM m52_{$m[1]} WHERE id=?");
            $lookup->execute([$id]);
            $r['owner'] = (int)$lookup->fetchColumn();
            if (!$r['owner']) refuse(404,'missing');
            $r[$op === 'issue' ? 'device' : 'id'] = $id;
        }
        if ($op === 'reissue') {
            array_push($fields,'deviceId','deviceRevision');
            $r['device'] = positive($body['deviceId'] ?? null);
            $r['deviceRev'] = positive($body['deviceRevision'] ?? null);
        }
        if (in_array($op,['issue','invite','reissue'],true)) {
            $fields[] = 'expiresAt';
            $until = $body['expiresAt'] ?? null;
            if (!is_string($until) || !preg_match('/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$/D',$until)) {
                refuse(422,'utc-required');
            }
            $r['until'] = str_replace('T',' ',substr($until,0,-1));
        }
    }
    if (array_diff(array_keys($body),$fields) || !is_string($r['reason'])
        || !in_array($r['reason'],Simulation::REASONS[$r['op']],true)) refuse(422,'fields-or-reason');
    return $r;
}

$path = parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);
$method = $_SERVER['REQUEST_METHOD'];
$origin = 'http://'.getenv('M54_HOST');
if ($method === 'POST' && ($_SERVER['HTTP_ORIGIN'] ?? '') !== $origin) refuse(403,'origin');
if (!in_array($method,['GET','POST'],true)) refuse(405,'method');
if ($path === '/lab' && getenv('M54_PREVIEW')) {
    if ($method === 'GET') {
        echo '<form method="post"><label>Disposable lab ticket <input name="ticket" type="password" autocomplete="off"></label><button>Open Cards</button></form>';
        exit;
    }
    $ticket = $_POST['ticket'] ?? null;
    $ticketFile = getenv('M54_PREVIEW');
    if (!is_string($ticket) || !is_file($ticketFile) || !hash_equals(file_get_contents($ticketFile),$ticket)) {
        refuse(403,'ticket');
    }
    if (!unlink($ticketFile)) refuse(403,'spent');
    setcookie('M54LAB',getenv('M54_ADMIN'),['httponly'=>true,'samesite'=>'Strict','path'=>'/']);
    header('Location: /cards',true,303);
    exit;
}
if (!str_starts_with($path,'/api/')) {
    if ($method !== 'GET') refuse(405,'method');
    $public = getenv('M54_PUBLIC');
    $file = match(true) {
        preg_match('~^/assets/[a-zA-Z0-9_.-]+\.(js|css)$~D',$path) === 1 => $path,
        $path === '/favicon.svg' => $path,
        $path === '/cards', $path === '/' => '/index.html',
        default => null
    };
    if (!$file || !$public || !is_file($public.$file)) refuse(404,'outside-preview');
    header('Content-Type: '.['js'=>'text/javascript','css'=>'text/css','svg'=>'image/svg+xml',
        'html'=>'text/html'][pathinfo($file,PATHINFO_EXTENSION)]);
    readfile($public.$file);
    exit;
}
try {
    session_save_path(getenv('M54_SESSIONS'));
    session_name('M54LAB');
    session_start(['use_strict_mode'=>1, 'cookie_httponly'=>1,'cookie_samesite'=>'Strict','use_only_cookies'=>1]);
    $actor = $_SESSION['panel'] ?? null;
    if (!is_int($actor)) refuse(401,'session');
    $csrf = $_SESSION['csrf'];
    $port = (int)getenv('M53_PORT');
    if (!$port || !getenv('M53_MARK') || !getenv('M53_PASS')) refuse(503,'lab');
    $db = new PDO("mysql:host=127.0.0.1;port=$port;dbname=access;charset=utf8mb4",'m53',
        getenv('M53_PASS'),[PDO::ATTR_EMULATE_PREPARES=>false,PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
    if (!hash_equals(getenv('M53_MARK'),$db->query('SELECT nonce FROM lab_marker')->fetchColumn())) refuse(503,'lab');
    $db->exec("SET time_zone='+00:00', sql_mode='STRICT_ALL_TABLES'");
    $check = $db->prepare('SELECT admin,active FROM users.users WHERE id=?');
    $check->execute([$actor]);
    $user = $check->fetch();
    if (!$user || !$user['active'] || !$user['admin']) refuse(403,'admin');
    if ($method === 'POST' && !hash_equals($csrf,$_SERVER['HTTP_X_CSRF_TOKEN'] ?? '')) refuse(403,'csrf');
    if ($method === 'POST' && $path === '/api/auth/logout') {
        session_destroy();
        reply(['ok'=>true]);
    }
    session_write_close();
    if ($method === 'GET') {
        if ($path === '/api/auth/me') reply(['user'=>['id'=>$actor,'username'=>'Lab administrator',
            'email'=>'admin@example.invalid','isAdmin'=>true,'version'=>'0.4.11 lab']]);
        if ($path === '/api/auth/csrf') reply(['token'=>$csrf]);
        if ($path === '/api/cards') reply(['cards'=>rows($db,'SELECT id,card_id,user_id,facility,firstname,lastname,active,doors,card_type FROM cards')]);
        if ($path === '/api/groups') reply(['groups'=>[]]);
        if ($path === '/api/schedules') reply(['schedules'=>[]]);
        if ($path !== '/api/v1/admin/employees') refuse(404,'outside-lab');
        $db->beginTransaction();
        $data = [
            'employees'=>rows($db,'SELECT e.id,e.label,e.enabled,e.revision,
                (SELECT COUNT(*) FROM m52_card_links l JOIN cards c ON c.id=l.card_pk
                 WHERE l.employee_id=e.id AND c.active=1) AS activeCards FROM m52_employees e ORDER BY e.id'),
            'devices'=>rows($db,'SELECT id,employee_id,state,revision FROM m52_devices ORDER BY id'),
            'credentials'=>rows($db,'SELECT id,employee_id,device_id,state,revision,expires_at,replaces_id FROM m52_credentials ORDER BY id'),
            'enrollments'=>rows($db,'SELECT id,employee_id,state,revision,expires_at FROM m52_enrollments ORDER BY id DESC'),
            'events'=>rows($db,'SELECT event_id,subject_kind,subject_id,action_name,reason_code,correlation_id
                FROM m52_events ORDER BY event_id DESC LIMIT 20'),
            'enforcement'=>false,
        ];
        $db->commit();
        reply($data);
    }
    $prefix = '/api/v1/admin/';
    if (!str_starts_with($path,$prefix) || $_GET) refuse(404,'route');
    $key = $_SERVER['HTTP_IDEMPOTENCY_KEY'] ?? '';
    if (!preg_match('/^[a-zA-Z0-9_-]{1,64}$/D',$key)) refuse(400,'idempotency-key');
    $request = command($db,substr($path,strlen($prefix)),inputBody());
    if ($request['op'] === 'invite') {
        // Only fictional employees exist in this marked lab. Stable across retries.
        $request['verified'] = true;
        $request['fixture'] = hash_hmac('sha256',"$actor/$key",getenv('M53_MARK'));
    }
    $result = (new Simulation($db,'2030-01-01 00:00:00'))->apply(['panel',$actor],$key,$request);
    reply(['receipt'=>$result,'historical'=>true,'enforcement'=>false],
        in_array($request['op'],['create','issue','invite','reissue'],true) ? 201 : 200);
} catch (JsonException) {
    refuse(400,'json');
} catch (Refusal $e) {
    refuse(match($e->getMessage()) {
        'missing'=>404, 'forbidden'=>403, 'stale'=>412, 'fixture-only','deadline','reason'=>422,
        default=>409,
    },$e->getMessage());
} catch (Throwable) {
    refuse(503,'lab-unavailable');
}
