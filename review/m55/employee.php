<?php
declare(strict_types=1);
// Separate loopback-only employee listener. No panel routes, admin cookies or control inputs.
if (PHP_SAPI !== 'cli-server' || !getenv('M55_HOST') ||
    ($_SERVER['HTTP_HOST'] ?? '') !== getenv('M55_HOST') ||
    $_SERVER['REMOTE_ADDR'] !== '127.0.0.1') {
    http_response_code(403);
    exit;
}
define('M54_LAB', true);
require __DIR__.'/../m53/Simulation.php';
header('Cache-Control: no-store');
header('X-Content-Type-Options: nosniff');
header("Content-Security-Policy: default-src 'none'; script-src 'self'; connect-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'");
header('Referrer-Policy: same-origin');

function sendResult(array $body, int $status=200): never {
    http_response_code($status);
    header('Content-Type: application/json');
    echo json_encode($body,JSON_THROW_ON_ERROR);
    exit;
}
function stopRequest(int $code): never { sendResult(['error'=>'request-declined'],$code); }
$path = $_SERVER['REQUEST_URI'];
$method = $_SERVER['REQUEST_METHOD'];
if ($method === 'GET' && $path === '/') {
    header('Content-Type: text/html; charset=utf-8');
    echo '<!doctype html><html lang="en"><meta name="viewport" content="width=device-width,initial-scale=1"><title>PiDoors employee lab</title><style>body{margin:0;background:#091421}#app{display:flex;margin:auto;max-width:480px;height:100dvh}</style><div id="app"></div><script src="/employee.js"></script></html>';
    exit;
}
if ($method === 'GET' && $path === '/employee.js') {
    header('Content-Type: text/javascript');
    $project = getenv('M56_PREVIEW') === '1' ? 'mobile-diagnostic' : 'mobile-employee';
    readfile(__DIR__."/../../prototypes/$project/preview-dist/employee.js");
    exit;
}
if ($path === '/favicon.ico') { http_response_code(204); exit; }
if (isset($_SERVER['HTTP_ORIGIN']) && $_SERVER['HTTP_ORIGIN'] !== 'http://'.getenv('M55_HOST')) stopRequest(403);
if (!str_starts_with($path,'/api/v1/me/')) stopRequest(404);
if (!preg_match('/^Bearer ([a-f0-9]{48})$/D', $_SERVER['HTTP_AUTHORIZATION'] ?? '', $match)) stopRequest(401);
$contextFile = getenv('M55_CONTEXT');
if (!$contextFile || !is_file($contextFile)) stopRequest(401);

try {
    $context = json_decode(file_get_contents($contextFile),true,flags:JSON_THROW_ON_ERROR);
    if (!hash_equals($context['digest'],hash('sha256',$match[1])) || time() >= $context['deadline']) stopRequest(401);
    $owner = $context['employee'];
    $invitation = $context['invitation'];
    require __DIR__.'/database.php';
    $now = '2030-01-01 00:00:00';
    if ($method === 'POST' && $path === "/api/v1/me/enrollments/$invitation/accept") {
        if (file_get_contents('php://input',false,null,0,1) !== '' || $_GET) stopRequest(400);
        // A lab profile stands in for independently verified identity and device binding.
        // The proof and idempotency key come from the private lab context, never the form.
        (new Simulation($db,$now))->apply(['employee',$owner],$context['key'],[
            'op'=>'accept','owner'=>$owner,'id'=>$invitation,'rev'=>$context['rev'],
            'identity'=>true,'binding'=>true,'fixture'=>$context['proof'],
        ]);
    } elseif ($method !== 'GET' || $path !== '/api/v1/me/state') {
        stopRequest(404);
    }
    // Always read a fresh snapshot, including on receipt replay.
    $db->beginTransaction();
    $read = $db->prepare("SELECT i.id,e.label,e.enabled,i.state AS invitation,i.expires_at AS deadline,
        d.id AS device,d.state AS deviceState FROM m52_employees e
        JOIN m52_enrollments i ON i.employee_id=e.id
        LEFT JOIN m52_devices d ON d.enrollment_id=i.id AND d.employee_id=e.id
        WHERE i.id=? AND e.id=?");
    $read->execute([$invitation,$owner]);
    $row = $read->fetch(PDO::FETCH_ASSOC);
    if (!$row || !$row['enabled']) stopRequest(403);
    unset($row['enabled']);
    if ($row['invitation']==='pending' && $row['deadline'] <= $now) $row['invitation']='expired';
    $read = $db->prepare("SELECT id,state,revision,expires_at AS expires FROM m52_credentials
        WHERE employee_id=? AND device_id=? ORDER BY
        CASE WHEN state IN ('active','suspended') THEN 0 ELSE 1 END,
        (SELECT MAX(event_id) FROM m52_events WHERE subject_kind='credential'
            AND subject_id=m52_credentials.id) DESC LIMIT 1");
    $read->execute([$owner,$row['device']]);
    $card = $read->fetch(PDO::FETCH_ASSOC) ?: null;
    if ($card && $card['state']!=='revoked' && $card['expires'] <= $now) $card['state']='expired';
    $db->commit();
    sendResult($row+['credential'=>$card,'enforcement'=>false]);
} catch (Refusal $error) {
    stopRequest(in_array($error->getMessage(),['disabled','forbidden'],true) ? 403 : 409);
} catch (Throwable) {
    stopRequest(503);
}
