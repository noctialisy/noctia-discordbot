CREATE TABLE `Trades` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `trade_id` int(11) DEFAULT NULL,
  `initiator_id` text DEFAULT NULL,
  `target_id` text DEFAULT NULL,
  `initiator_gold` int(11) DEFAULT 0,
  `target_gold` int(11) DEFAULT 0,
  `initiator_items` text DEFAULT NULL,
  `target_items` text DEFAULT NULL,
  `initiator_accepted` int(11) DEFAULT 0,
  `target_accepted` int(11) DEFAULT 0,
  `status` text DEFAULT 'pending',
  `created_at` timestamp DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`)
);