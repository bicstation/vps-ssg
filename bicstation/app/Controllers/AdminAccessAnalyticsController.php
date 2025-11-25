<?php
// App/Controllers/AdminAccessAnalyticsController.php

namespace App\Controllers;

use App\Controllers\Controller;
use App\Models\AccessLog;

class AdminAccessAnalyticsController extends Controller
{
    public function __construct()
    {
        parent::__construct();
        $this->requireAdmin();
    }
    
    public function index()
    {
        $totalViews = AccessLog::countAll();
        $this->render('admin/analytics/index', ['totalViews' => $totalViews]);
    }
}
