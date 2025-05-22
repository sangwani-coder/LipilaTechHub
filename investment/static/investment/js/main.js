$(document).ready(function() {
    // Handle close investment modal
    $('.close-investment').click(function(e) {
        e.preventDefault();
        var investmentId = $(this).data('investment-id');
        var formAction = "{% url 'investment:investment_close' 0 %}".replace('0', investmentId);
        $('#closeInvestmentForm').attr('action', formAction);
        $('#closeInvestmentModal').modal('show');
    });
});