-- phpMyAdmin SQL Dump
-- version 5.2.1
-- https://www.phpmyadmin.net/
--
-- Host: 127.0.0.1
-- Generation Time: Mar 03, 2025 at 04:58 AM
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
  `Emailid` varchar(100) DEFAULT NULL,
  `City` varchar(50) DEFAULT NULL,
  `shift` varchar(10) DEFAULT NULL,
  `course_code` varchar(255) DEFAULT NULL,
  `coursecount` int(10) DEFAULT NULL,
  `coursename` varchar(200) DEFAULT NULL,
  `Subject Name` varchar(200) DEFAULT NULL,
  `HallTicket Template Name` varchar(200) DEFAULT NULL,
  `Student` varchar(25) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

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

--
-- Indexes for dumped tables
--

--
-- Indexes for table `ht_details`
--
ALTER TABLE `ht_details`
  ADD PRIMARY KEY (`id`),
  ADD KEY `Emailid` (`Emailid`),
  ADD KEY `City` (`City`),
  ADD KEY `shift` (`shift`);

--
-- Indexes for table `qp_details`
--
ALTER TABLE `qp_details`
  ADD PRIMARY KEY (`id`);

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
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
