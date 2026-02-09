-- phpMyAdmin SQL Dump
-- version 5.2.1
-- https://www.phpmyadmin.net/
--
-- Host: 127.0.0.1
-- Generation Time: Nov 24, 2025 at 01:59 PM
-- Server version: 10.4.32-MariaDB
-- PHP Version: 8.2.12

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Database: `test`
--

-- --------------------------------------------------------

--
-- Table structure for table `final_response_row_wise`
--

CREATE TABLE `final_response_row_wise` (
  `Hall Ticket Number` varchar(50) DEFAULT NULL,
  `Question Id` varchar(255) DEFAULT NULL,
  `Result` varchar(50) DEFAULT NULL,
  `Score` decimal(10,2) DEFAULT NULL,
  `Selected Option ID/Value` longtext DEFAULT NULL,
  `id` int(11) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;

-- --------------------------------------------------------

--
-- Table structure for table `qp`
--

CREATE TABLE `qp` (
  `no` int(11) NOT NULL,
  `Subject Code` varchar(20) DEFAULT NULL,
  `courseid` varchar(200) DEFAULT NULL,
  `shift` varchar(20) DEFAULT NULL,
  `qpid` varchar(255) DEFAULT NULL,
  `type` varchar(255) DEFAULT NULL,
  `mark` varchar(255) DEFAULT NULL,
  `qustion` text DEFAULT NULL,
  `examdate` varchar(10) DEFAULT NULL,
  `option_id_sequence` varchar(255) DEFAULT NULL,
  `correct_option_id` varchar(255) DEFAULT NULL,
  `option_count` varchar(10) DEFAULT NULL,
  `correct_option` varchar(50) DEFAULT NULL,
  `option1` text DEFAULT NULL,
  `option2` text DEFAULT NULL,
  `option3` text DEFAULT NULL,
  `option4` text DEFAULT NULL,
  `option5` text DEFAULT NULL,
  `option6` text DEFAULT NULL,
  `option7` text DEFAULT NULL,
  `option8` text DEFAULT NULL,
  `option9` text DEFAULT NULL,
  `option10` text DEFAULT NULL,
  `option11` text DEFAULT NULL,
  `option12` text DEFAULT NULL,
  `option13` text DEFAULT NULL,
  `option14` text DEFAULT NULL,
  `option15` text DEFAULT NULL,
  `option16` text DEFAULT NULL,
  `option17` text DEFAULT NULL,
  `option18` text DEFAULT NULL,
  `option19` text DEFAULT NULL,
  `option20` text DEFAULT NULL,
  `option21` text DEFAULT NULL,
  `option22` text DEFAULT NULL,
  `option23` text DEFAULT NULL,
  `option24` text DEFAULT NULL,
  `option25` text DEFAULT NULL,
  `solutions` longtext DEFAULT NULL,
  `remarks` longtext DEFAULT NULL,
  `question_correct` varchar(10) DEFAULT NULL COMMENT 'Is the question given correct?',
  `option_set_correct` varchar(10) DEFAULT NULL COMMENT 'Is the answer set (marked in green) the correct option?',
  `correct_percentage` decimal(10,2) DEFAULT NULL,
  `partial_correct` decimal(10,2) DEFAULT NULL,
  `wrong_percentage` decimal(10,2) DEFAULT NULL,
  `unanswered_percentage` decimal(10,2) DEFAULT NULL,
  `options_percentage` longtext DEFAULT NULL,
  `topper_correct_percentage` decimal(10,2) DEFAULT NULL,
  `topper_partial_correct` decimal(10,2) DEFAULT NULL,
  `topper_wrong_percentage` decimal(10,2) DEFAULT NULL,
  `topper_unanswered_percentage` decimal(10,2) DEFAULT NULL,
  `topper_options_percentage` longtext DEFAULT NULL,
  `affected_count` int(11) DEFAULT NULL,
  `exam_id` tinyint(4) NOT NULL DEFAULT 1,
  `queries` text DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8 COLLATE=utf8_general_ci;

--
-- Indexes for dumped tables
--

--
-- Indexes for table `final_response_row_wise`
--
ALTER TABLE `final_response_row_wise`
  ADD PRIMARY KEY (`id`),
  ADD KEY `Hall Ticket Number` (`Hall Ticket Number`),
  ADD KEY `Question Id` (`Question Id`),
  ADD KEY `Result` (`Result`);

--
-- Indexes for table `qp`
--
ALTER TABLE `qp`
  ADD PRIMARY KEY (`no`),
  ADD KEY `qpid` (`qpid`),
  ADD KEY `courseid` (`courseid`),
  ADD KEY `correct_option_id` (`correct_option_id`),
  ADD KEY `Subject Code` (`Subject Code`),
  ADD KEY `qpid_2` (`qpid`),
  ADD KEY `type` (`type`),
  ADD KEY `exam_id` (`exam_id`);

--
-- AUTO_INCREMENT for dumped tables
--

--
-- AUTO_INCREMENT for table `final_response_row_wise`
--
ALTER TABLE `final_response_row_wise`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT for table `qp`
--
ALTER TABLE `qp`
  MODIFY `no` int(11) NOT NULL AUTO_INCREMENT;
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
