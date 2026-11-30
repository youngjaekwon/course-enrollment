# 0012. 업로드 파일 저장소: 개발은 로컬 디스크, 운영은 S3

- 상태: 승인
- 날짜: 2026-11-30

## 맥락

- 교육 대표 이미지는 admin에서 업로드합니다(#1).
- 업로드 파일을 앱 서버 디스크에 두면 서버를 늘리거나 컨테이너를 교체할 때 파일이 따라오지 않습니다. 운영은 AWS를 전제로 합니다(#20).
- 개발 단계에서는 외부 서비스 없이 바로 확인할 수 있어야 합니다.
- 운영 형태(`compose.yml`)로 실행할 때는 S3 경로까지 로컬에서 확인할 수 있어야 합니다.

## 결정

**저장소 선택**

- settings의 `STORAGES["default"]`로 저장소를 고릅니다.
- `local`, `test`: Django 기본 `FileSystemStorage`를 씁니다. 개발 스택은 파일을 `media` 볼륨에 두고, Nginx가 `/media/`로 서빙합니다.
- `production`: django-storages의 `S3Storage`를 씁니다. 버킷과 리전은 환경변수로 받습니다. 자격 증명은 boto3 기본 체인으로 찾으므로 AWS에서는 IAM 역할을 씁니다.

**URL과 덮어쓰기**

- 이미지 URL은 서명하지 않습니다(`querystring_auth=False`). 교육 이미지는 공개 정보입니다. 또 교육 상세는 캐싱하므로([ADR 0006](0006-caching-strategy.md)) 만료되는 서명 URL을 캐시에 담을 수 없습니다.
- 버킷은 객체 읽기(`s3:GetObject`)만 공개합니다. 쓰기와 목록 조회는 막습니다.
- 같은 이름으로 올려도 덮어쓰지 않습니다(`file_overwrite=False`). 기본값(`True`)이면 다른 교육의 `cover.png`를 덮어씁니다.
- 브라우저가 쓰는 주소는 `AWS_S3_CUSTOM_DOMAIN`으로 정합니다. compose에서는 `localhost:8333/<버킷>`을 쓰고, AWS에서는 #20에서 정한 도메인을 넣습니다.

**로컬 S3: SeaweedFS**

- 운영 형태 compose는 S3 대신 SeaweedFS(`weed mini`, 버전 고정)를 띄웁니다. 버킷은 SeaweedFS가 시작할 때 만듭니다.
- `s3-init`(aws-cli)가 표준 S3 API(`put-bucket-policy`)로 공개 읽기 정책을 넣습니다. AWS에서 하는 설정과 같은 방식입니다.
- 개발 스택(`compose.override.yml`)에서는 프로필로 `s3`와 `s3-init`를 끕니다.

## 검토한 대안

- **개발에도 SeaweedFS 사용**: 운영과 같은 경로를 쓰게 되지만 개발 중에도 컨테이너가 하나 더 필요합니다. 개발 단계는 로컬 디스크를 쓰기로 했습니다.
- **MinIO**: 가장 널리 쓰였습니다. 하지만 2025년 10월부터 커뮤니티판 Docker 이미지를 배포하지 않고, 2026년에 저장소가 아카이브되어 보안 패치가 나오지 않습니다.
- **LocalStack**: 2026년 3월부터 무료 플랜도 계정과 인증 토큰이 있어야 실행됩니다.
- **RustFS**: MinIO와 가장 비슷하지만 2026년 9월에야 1.0이 나왔고, 그 전 버전에서 심각한 취약점이 여러 번 보고됐습니다.
- **Garage**: AGPL입니다. 버킷 정책을 지원하지 않고 초기 설정 단계가 많습니다.
- **S3Proxy**: 가볍지만 핵심 의존성인 jclouds가 2025년에 Apache Attic으로 옮겨졌습니다.
- **서명 URL**: 버킷을 완전히 비공개로 둘 수 있지만 위의 캐싱 문제가 생깁니다.

## 결과

- 개발과 운영의 저장소가 다르므로, S3에서만 생기는 문제(권한, URL)는 운영 형태 compose로 확인합니다.
- 운영 settings는 `AWS_STORAGE_BUCKET_NAME`, `AWS_S3_REGION_NAME`이 없으면 시작하지 않습니다. `make check`의 production 검사도 이 값을 읽으므로 `.env`에 있어야 합니다.
- AWS에서 버킷을 직접 공개할지, CloudFront로 감쌀지는 #20에서 정합니다. 어느 쪽이든 `AWS_S3_CUSTOM_DOMAIN`만 바꾸면 됩니다.
