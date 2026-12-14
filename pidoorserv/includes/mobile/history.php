<?php
declare(strict_types=1);
namespace PiDoors\Mobile;
use PDO;

// Only subjects with authoritative employee ownership are eligible.
function employeeHistory(PDO $db, int $owner, ?string $before): array {
    if ($before !== null && (strlen($before)>20 ||
        (strlen($before)===20 && strcmp($before,'18446744073709551615')>0))) refuse(400,'cursor');
    $exists = $db->prepare('SELECT id FROM m52_employees WHERE id=?');
    $exists->execute([$owner]);
    if (!$exists->fetchColumn()) refuse(404,'missing');
    $params = [$owner,$owner,$owner,$owner];
    $cursor = '';
    if ($before !== null) {
        $cursor = ' AND e.event_id < CAST(? AS DECIMAL(20,0))';
        $params[] = $before;
    }
    $read = $db->prepare("SELECT CAST(e.event_id AS CHAR) AS event_id,e.occurred_at,
        e.subject_kind,e.subject_id,e.action_name,e.before_state,e.after_state,
        e.revision,e.reason_code,e.correlation_id,o.actor_kind,o.actor_id
        FROM m52_events e LEFT JOIN m52_operations o ON o.correlation_id=e.correlation_id
        WHERE ((e.subject_kind='employee' AND e.subject_id=?)
            OR (e.subject_kind='enrollment' AND e.subject_id IN
                (SELECT id FROM m52_enrollments WHERE employee_id=?))
            OR (e.subject_kind='device' AND e.subject_id IN
                (SELECT id FROM m52_devices WHERE employee_id=?))
            OR (e.subject_kind='credential' AND e.subject_id IN
                (SELECT id FROM m52_credentials WHERE employee_id=?)))
        $cursor ORDER BY e.event_id DESC LIMIT 11");
    $read->execute($params);
    $events = $read->fetchAll(PDO::FETCH_ASSOC);
    $more = count($events)>10;
    if ($more) array_pop($events);
    return ['employeeId'=>$owner,'events'=>$events,'before'=>$more ? $events[9]['event_id'] : null];
}

