/* CREATE TABLE ghost (id int); */
CREATE TABLE IF NOT EXISTS `회원` (
  `회원ID` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '회원 번호',
  `이메일` VARCHAR(120) NOT NULL COMMENT '로그인, 주소(쉼표, 괄호) 1) 포함',
  `등급` ENUM('일반','우수') NOT NULL DEFAULT '일반',
  `추천인ID` BIGINT NULL,
  PRIMARY KEY (`회원ID`), UNIQUE KEY `uk` (`이메일`), KEY `idx` (`추천인ID`),
  CONSTRAINT `fk` FOREIGN KEY (`추천인ID`) REFERENCES `회원` (`회원ID`) ON DELETE SET NULL
) ENGINE=InnoDB COMMENT='회원 기본';
CREATE TABLE `설정` (`설정ID` INT PRIMARY KEY, `key` TEXT, period VARCHAR(7), `index` INT, check_date DATE);
CREATE VIEW v_회원 AS SELECT * FROM `회원`;
