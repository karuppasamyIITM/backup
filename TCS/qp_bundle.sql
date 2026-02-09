-- phpMyAdmin SQL Dump
-- version 5.2.1
-- https://www.phpmyadmin.net/
--
-- Host: 127.0.0.1
-- Generation Time: Oct 25, 2024 at 12:52 PM
-- Server version: 10.4.28-MariaDB
-- PHP Version: 8.2.4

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
-- Table structure for table `ht_details`
--

CREATE TABLE `ht_details` (
  `id` int(11) NOT NULL,
  `seating_number` int(11) DEFAULT NULL,
  `unique_id` int(11) DEFAULT NULL,
  `Emailid` varchar(100) DEFAULT NULL,
  `name` varchar(100) DEFAULT NULL,
  `dob` varchar(20) DEFAULT NULL,
  `courseid` varchar(200) DEFAULT NULL,
  `coursename` varchar(200) DEFAULT NULL,
  `Subject Name` varchar(200) DEFAULT NULL,
  `exam_type` varchar(20) DEFAULT NULL,
  `exam_date` varchar(20) DEFAULT NULL,
  `exam_session` varchar(5) DEFAULT NULL,
  `TC_Code` varchar(10) DEFAULT NULL,
  `City` varchar(50) DEFAULT NULL,
  `state` varchar(50) DEFAULT NULL,
  `gender` varchar(50) DEFAULT NULL,
  `pwd` varchar(10) DEFAULT NULL,
  `Extra time` varchar(10) DEFAULT NULL,
  `pwd_category` varchar(50) DEFAULT NULL,
  `Scribe` varchar(10) DEFAULT NULL,
  `city_code` varchar(10) DEFAULT NULL,
  `RollNumber` varchar(20) DEFAULT NULL,
  `loginid` varchar(20) DEFAULT NULL,
  `password` varchar(20) DEFAULT NULL,
  `application_number` varchar(20) DEFAULT NULL,
  `photo` varchar(50) DEFAULT NULL,
  `signature` varchar(50) DEFAULT NULL,
  `shift` varchar(10) DEFAULT NULL,
  `HallTicket Template Name` varchar(50) DEFAULT NULL,
  `Audio` varchar(10) DEFAULT NULL,
  `HallTicket Name` varchar(50) DEFAULT NULL,
  `Student` varchar(20) DEFAULT NULL,
  `Age` int(11) DEFAULT NULL,
  `HTLink` text DEFAULT NULL,
  `pen_paper` varchar(10) DEFAULT NULL,
  `graph_sheet` varchar(10) DEFAULT NULL,
  `pen_paper_count` int(11) DEFAULT NULL,
  `AUDIO_NETBOOT` varchar(10) DEFAULT NULL,
  `PWD NOT IN PH` varchar(10) DEFAULT NULL,
  `course_code` varchar(255) DEFAULT NULL,
  `pin_code` varchar(50) DEFAULT '0',
  `coursecount` int(10) DEFAULT NULL,
  `Level` varchar(20) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Table structure for table `profile_details`
--

CREATE TABLE `profile_details` (
  `id` int(11) NOT NULL,
  `program` varchar(20) NOT NULL,
  `email` varchar(100) NOT NULL,
  `RollNumber` varchar(20) DEFAULT NULL,
  `Name` varchar(100) NOT NULL,
  `DOB` varchar(20) NOT NULL,
  `password` varchar(20) NOT NULL,
  `Gender` varchar(10) NOT NULL,
  `PWD` varchar(10) NOT NULL,
  `TypeOfDisability` varchar(20) NOT NULL,
  `photo` varchar(30) NOT NULL,
  `sign` varchar(30) NOT NULL,
  `Pincode` int(11) NOT NULL,
  `Age` int(11) NOT NULL,
  `Level` varchar(20) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;

-- --------------------------------------------------------

--
-- Table structure for table `qp_details`
--

CREATE TABLE `qp_details` (
  `id` int(11) NOT NULL,
  `course_code` varchar(255) DEFAULT NULL,
  `coursename` varchar(255) DEFAULT NULL,
  `Subject Name` varchar(255) DEFAULT NULL,
  `HallTicket Template Name` varchar(255) DEFAULT NULL,
  `shift` varchar(10) DEFAULT NULL,
  `course_count` varchar(10) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Table structure for table `tc_details`
--

CREATE TABLE `tc_details` (
  `id` int(11) NOT NULL,
  `state` varchar(50) DEFAULT NULL,
  `city` varchar(50) DEFAULT NULL,
  `tc_code` int(11) DEFAULT NULL,
  `tc_center` varchar(255) DEFAULT NULL,
  `tc_address` varchar(255) DEFAULT NULL,
  `node_count_an` int(11) DEFAULT NULL,
  `ph_friendly` varchar(10) DEFAULT NULL,
  `os` varchar(200) DEFAULT NULL,
  `pincode` varchar(10) DEFAULT NULL,
  `node_count_fn` int(11) DEFAULT NULL,
  `center_count` int(11) NOT NULL,
  `priority` int(11) NOT NULL DEFAULT 5
) ENGINE=InnoDB DEFAULT CHARSET=utf8 COLLATE=utf8_general_ci;

--
-- Indexes for dumped tables
--

--
-- Indexes for table `ht_details`
--
ALTER TABLE `ht_details`
  ADD PRIMARY KEY (`id`),
  ADD KEY `Emailid` (`Emailid`),
  ADD KEY `TC_Code` (`TC_Code`),
  ADD KEY `City` (`City`),
  ADD KEY `pwd` (`pwd`),
  ADD KEY `shift` (`shift`),
  ADD KEY `pin_code` (`pin_code`);

--
-- Indexes for table `profile_details`
--
ALTER TABLE `profile_details`
  ADD KEY `email` (`email`),
  ADD KEY `Pincode` (`Pincode`),
  ADD KEY `program` (`program`);

--
-- Indexes for table `qp_details`
--
ALTER TABLE `qp_details`
  ADD PRIMARY KEY (`id`);

--
-- Indexes for table `tc_details`
--
ALTER TABLE `tc_details`
  ADD PRIMARY KEY (`id`),
  ADD KEY `city` (`city`),
  ADD KEY `state` (`state`),
  ADD KEY `tc_code` (`tc_code`),
  ADD KEY `pincode` (`pincode`);

--
-- AUTO_INCREMENT for dumped tables
--

--
-- AUTO_INCREMENT for table `ht_details`
--
ALTER TABLE `ht_details`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT for table `qp_details`
--
ALTER TABLE `qp_details`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT for table `tc_details`
--
ALTER TABLE `tc_details`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT;
COMMIT;



CREATE TABLE `ht_details` (
  `id` int(11) NOT NULL, 
  `Emailid` varchar(100) DEFAULT NULL, 
  `City` varchar(50) DEFAULT NULL, 
  `shift` varchar(10) DEFAULT NULL, 
  `course_code` varchar(255) DEFAULT NULL, 
  `coursecount` int(10) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

ALTER TABLE `ht_details`
  ADD PRIMARY KEY (`id`),
  ADD KEY `Emailid` (`Emailid`),
  ADD KEY `City` (`City`),
  ADD KEY `shift` (`shift`);



ALTER TABLE `ht_details` ADD `coursename` VARCHAR(200) NULL DEFAULT NULL AFTER `coursecount`, ADD `Subject Name` VARCHAR(200) NULL DEFAULT NULL AFTER `coursename`, ADD `HallTicket Template Name` VARCHAR(200) NULL DEFAULT NULL AFTER `Subject Name`;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
