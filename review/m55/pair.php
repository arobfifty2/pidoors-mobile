<?php
declare(strict_types=1);
if (PHP_SAPI !== 'cli') exit(1);
require __DIR__.'/database.php';
// Only the operator selects a synthetic person. Resolve the private invitation from the
// existing ledger and check its digest. The phone never chooses a database identity.
$find = $db->prepare("SELECT i.id,i.revision,i.verifier_digest,o.actor_id,o.request_id
    FROM m52_enrollments i JOIN m52_employees e ON e.id=i.employee_id
    JOIN m52_events v ON v.subject_kind='enrollment' AND v.subject_id=i.id AND v.action_name='invite'
    JOIN m52_operations o ON v.correlation_id=o.correlation_id AND o.actor_kind='panel'
    WHERE e.enabled=1 AND e.id=? AND i.state='pending' AND i.expires_at>'2030-01-01 00:00:00'");
$find->execute([(int)$argv[1]]);
$row = $find->fetch(PDO::FETCH_ASSOC);
if (!$row) exit(2);
$proof = hash_hmac('sha256',$row['actor_id'].'/'.$row['request_id'],getenv('M53_MARK'));
if (!hash_equals($row['verifier_digest'],hash('sha256',$proof,true))) exit(3);
echo json_encode(['employee'=>(int)$argv[1],'invitation'=>$row['id'],'rev'=>$row['revision'],
    'proof'=>$proof,'key'=>'employee-'.$row['id']],JSON_THROW_ON_ERROR);
