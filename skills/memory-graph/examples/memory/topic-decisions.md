# decisions

## decision.db

<!-- openclaw-memory-claim:cl_db_choice -->
<!-- openclaw-memory-claim-json:{"claim_id": "cl_db_choice", "claim_key": "decision.db", "status": "current", "created_at": "2025-10-03T00:00:00.000Z", "updated_at": "2025-10-03T00:00:00.000Z", "supersedes": [], "superseded_by": [], "contradicts": [], "evidence": [{"evidence_id": "ev_cl_db_choice", "path": "memory/2025-10-03.md", "anchor_id": "cl_db_choice", "content_hash": "7ffa96147b1efac9fc7882b4b33450184053c5fc3455c3b8b376543951e28f7f", "source_document_hash": "7ffa96147b1efac9fc7882b4b33450184053c5fc3455c3b8b376543951e28f7f", "captured_at": "2025-10-03T00:00:00.000Z", "source_type": "conversation", "source_actor": "agent"}], "writer_version": "memory-writer-contract-v1", "extraction_version": "claim-extraction-contract-v1"} -->
- Status: current
- Claim: 김민수는 결제 서비스 DB로 PostgreSQL을 선택했다 왜냐하면 트랜잭션 격리 수준과 JSONB 인덱스가 필요했기 때문이다.
- Confidence: 1
- Evidence: memory/2025-10-03.md (ev_cl_db_choice)
- Updated: 2025-10-03T00:00:00.000Z

## decision.release

<!-- openclaw-memory-claim:cl_release_stop -->
<!-- openclaw-memory-claim-json:{"claim_id": "cl_release_stop", "claim_key": "decision.release", "status": "current", "created_at": "2025-10-03T00:00:00.000Z", "updated_at": "2025-10-03T00:00:00.000Z", "supersedes": [], "superseded_by": [], "contradicts": [], "evidence": [{"evidence_id": "ev_cl_release_stop", "path": "memory/2025-10-03.md", "anchor_id": "cl_release_stop", "content_hash": "42190966b06399dd512a0c6ed9bc683cf853a38aa9ff6fe0aead51c017c91f3b", "source_document_hash": "42190966b06399dd512a0c6ed9bc683cf853a38aa9ff6fe0aead51c017c91f3b", "captured_at": "2025-10-03T00:00:00.000Z", "source_type": "conversation", "source_actor": "agent"}], "writer_version": "memory-writer-contract-v1", "extraction_version": "claim-extraction-contract-v1"} -->
- Status: current
- Claim: 박지영은 3.2 릴리스 배포를 중단했다 왜냐하면 결제 API 응답 지연이 2초를 넘었기 때문이다.
- Confidence: 1
- Evidence: memory/2025-10-03.md (ev_cl_release_stop)
- Updated: 2025-10-03T00:00:00.000Z

## incident.latency

<!-- openclaw-memory-claim:cl_latency_cause -->
<!-- openclaw-memory-claim-json:{"claim_id": "cl_latency_cause", "claim_key": "incident.latency", "status": "current", "created_at": "2025-10-03T00:00:00.000Z", "updated_at": "2025-10-03T00:00:00.000Z", "supersedes": [], "superseded_by": [], "contradicts": [], "evidence": [{"evidence_id": "ev_cl_latency_cause", "path": "memory/2025-10-03.md", "anchor_id": "cl_latency_cause", "content_hash": "d4c21ef06f91bc4f0887518b272858337ef7d04eadb2b392a5091c1525d8b25e", "source_document_hash": "d4c21ef06f91bc4f0887518b272858337ef7d04eadb2b392a5091c1525d8b25e", "captured_at": "2025-10-03T00:00:00.000Z", "source_type": "conversation", "source_actor": "agent"}], "writer_version": "memory-writer-contract-v1", "extraction_version": "claim-extraction-contract-v1"} -->
- Status: current
- Claim: 커넥션 풀 크기를 10으로 줄인 설정 변경 때문에 결제 API 응답 지연이 발생했다.
- Confidence: 1
- Evidence: memory/2025-10-03.md (ev_cl_latency_cause)
- Updated: 2025-10-03T00:00:00.000Z

## policy.review

<!-- openclaw-memory-claim:cl_policy -->
<!-- openclaw-memory-claim-json:{"claim_id": "cl_policy", "claim_key": "policy.review", "status": "current", "created_at": "2025-10-03T00:00:00.000Z", "updated_at": "2025-10-03T00:00:00.000Z", "supersedes": [], "superseded_by": [], "contradicts": [], "evidence": [{"evidence_id": "ev_cl_policy", "path": "memory/2025-10-03.md", "anchor_id": "cl_policy", "content_hash": "eceb12b621581a8ecd6b978ede4a357957489b582dbc660a5070498db827d194", "source_document_hash": "eceb12b621581a8ecd6b978ede4a357957489b582dbc660a5070498db827d194", "captured_at": "2025-10-03T00:00:00.000Z", "source_type": "conversation", "source_actor": "agent"}], "writer_version": "memory-writer-contract-v1", "extraction_version": "claim-extraction-contract-v1"} -->
- Status: current
- Claim: 이서연은 모든 DB 마이그레이션에 2인 리뷰를 요구한다.
- Confidence: 1
- Evidence: memory/2025-10-03.md (ev_cl_policy)
- Updated: 2025-10-03T00:00:00.000Z

## decision.cache

<!-- openclaw-memory-claim:cl_en_decision -->
<!-- openclaw-memory-claim-json:{"claim_id": "cl_en_decision", "claim_key": "decision.cache", "status": "current", "created_at": "2025-10-03T00:00:00.000Z", "updated_at": "2025-10-03T00:00:00.000Z", "supersedes": [], "superseded_by": [], "contradicts": [], "evidence": [{"evidence_id": "ev_cl_en_decision", "path": "memory/2025-10-03.md", "anchor_id": "cl_en_decision", "content_hash": "5d7d9a0cea000e8db98d77767f622f372eca9a732fd6257390938a8269f6dfb8", "source_document_hash": "5d7d9a0cea000e8db98d77767f622f372eca9a732fd6257390938a8269f6dfb8", "captured_at": "2025-10-03T00:00:00.000Z", "source_type": "conversation", "source_actor": "agent"}], "writer_version": "memory-writer-contract-v1", "extraction_version": "claim-extraction-contract-v1"} -->
- Status: current
- Claim: Alex decided to adopt Redis for session caching because login latency was above 800 ms.
- Confidence: 1
- Evidence: memory/2025-10-03.md (ev_cl_en_decision)
- Updated: 2025-10-03T00:00:00.000Z

## project.payments

<!-- openclaw-memory-claim:cl_project -->
<!-- openclaw-memory-claim-json:{"claim_id": "cl_project", "claim_key": "project.payments", "status": "current", "created_at": "2025-10-03T00:00:00.000Z", "updated_at": "2025-10-03T00:00:00.000Z", "supersedes": [], "superseded_by": [], "contradicts": [], "evidence": [{"evidence_id": "ev_cl_project", "path": "memory/2025-10-03.md", "anchor_id": "cl_project", "content_hash": "6b66e77ca4dfcc0835c1745f0a17966bb0baf280763483167a652f356b4eeea0", "source_document_hash": "6b66e77ca4dfcc0835c1745f0a17966bb0baf280763483167a652f356b4eeea0", "captured_at": "2025-10-03T00:00:00.000Z", "source_type": "conversation", "source_actor": "agent"}], "writer_version": "memory-writer-contract-v1", "extraction_version": "claim-extraction-contract-v1"} -->
- Status: current
- Claim: Mina leads the Payments Revamp project.
- Confidence: 1
- Evidence: memory/2025-10-03.md (ev_cl_project)
- Updated: 2025-10-03T00:00:00.000Z

## event.retro

<!-- openclaw-memory-claim:cl_meeting -->
<!-- openclaw-memory-claim-json:{"claim_id": "cl_meeting", "claim_key": "event.retro", "status": "current", "created_at": "2025-10-03T00:00:00.000Z", "updated_at": "2025-10-03T00:00:00.000Z", "supersedes": [], "superseded_by": [], "contradicts": [], "evidence": [{"evidence_id": "ev_cl_meeting", "path": "memory/2025-10-03.md", "anchor_id": "cl_meeting", "content_hash": "e76ccc34c9fc13a77454245a417339ce643f11cae6bc42a40acff46a73be4970", "source_document_hash": "e76ccc34c9fc13a77454245a417339ce643f11cae6bc42a40acff46a73be4970", "captured_at": "2025-10-03T00:00:00.000Z", "source_type": "conversation", "source_actor": "agent"}], "writer_version": "memory-writer-contract-v1", "extraction_version": "claim-extraction-contract-v1"} -->
- Status: current
- Claim: 2025-10-02 회고에서 팀은 배포 전 부하 테스트를 필수로 하기로 합의했다.
- Confidence: 1
- Evidence: memory/2025-10-03.md (ev_cl_meeting)
- Updated: 2025-10-03T00:00:00.000Z

## project.payments-member

<!-- openclaw-memory-claim:cl_join -->
<!-- openclaw-memory-claim-json:{"claim_id": "cl_join", "claim_key": "project.payments-member", "status": "current", "created_at": "2025-10-03T00:00:00.000Z", "updated_at": "2025-10-03T00:00:00.000Z", "supersedes": [], "superseded_by": [], "contradicts": [], "evidence": [{"evidence_id": "ev_cl_join", "path": "memory/2025-10-03.md", "anchor_id": "cl_join", "content_hash": "23747dbb682dee7a71f945c3b7fabf339fec78fc658b1b973206aa128f2a58b3", "source_document_hash": "23747dbb682dee7a71f945c3b7fabf339fec78fc658b1b973206aa128f2a58b3", "captured_at": "2025-10-03T00:00:00.000Z", "source_type": "conversation", "source_actor": "agent"}], "writer_version": "memory-writer-contract-v1", "extraction_version": "claim-extraction-contract-v1"} -->
- Status: current
- Claim: 김민수는 Payments Revamp 프로젝트에 참여한다.
- Confidence: 1
- Evidence: memory/2025-10-03.md (ev_cl_join)
- Updated: 2025-10-03T00:00:00.000Z
